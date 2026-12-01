"""Offline protocol fixtures: byte layout, fragmented frames and corrupt lengths."""
import base64
from datetime import datetime,timedelta
from pathlib import Path
import struct
import sys
import unittest
from urllib.parse import parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from v360_client.protocol import *
from v360_client.account import login_request,devices_request,encrypt_web_password,decrypt_web_field


class ProtocolTests(unittest.TestCase):
    def test_command_golden_bytes(self):
        raw=build_command(1289,b'\0',3)
        self.assertEqual(raw.hex(),'88887676010000000905000000000000030000000000000000')
        command=PacketDecoder('command').feed(raw)[0]
        self.assertEqual((command.command,command.camera_index,command.payload),(1289,3,b'\0'))

    def test_fragmented_multiple_commands(self):
        raw=build_command(1,b'ab')+build_command(3,b'')
        decoder=PacketDecoder('command');out=[]
        for byte in raw:out.extend(decoder.feed(bytes([byte])))
        self.assertEqual([r.command for r in out],[1,3]);self.assertFalse(decoder.buffer)

    def test_login_exact_offsets_utf8(self):
        data=login_payload('тест',0x12345678)
        self.assertEqual(len(data),72);self.assertEqual(data[:8],'тест'.encode())
        self.assertEqual(data[64:68],b'\0'*4);self.assertEqual(data[68:],b'\x78\x56\x34\x12')
        for value in ('','x'*65,'a\0b'):
            with self.assertRaises(ValueError):login_payload(value,1)

    def test_live_requests_audio_and_uid_low16(self):
        raw=live_payload(user_id=0x12345678)
        self.assertEqual(len(raw),20);self.assertEqual(struct.unpack_from('<III',raw),(2,2,0))
        self.assertEqual(raw[12:18],b'\0'*6);self.assertEqual(raw[18:],b'\x78\x56')

    def test_live_header_fragmentation_and_hevc(self):
        raw=struct.pack('<7I4B',VIDEO_MAGIC,4,0xFFFFFFF0,17,9,2,5,0,3,0,0)+b'data'
        decoder=PacketDecoder('live');self.assertEqual(decoder.feed(raw[:31]),[])
        frame=decoder.feed(raw[31:])[0]
        self.assertEqual((frame.video_codec,frame.keyframe,frame.camera_index,frame.pts_raw),('hevc',True,3,0xFFFFFFF0))
        self.assertEqual(frame.payload,b'data')

    def test_audio_is_not_misclassified_as_video(self):
        raw=struct.pack('<8I',AUDIO_MAGIC,3,1024,1,0,1,82,0)+b'pcm'
        frame=PacketDecoder('live').feed(raw)[0]
        self.assertIsNone(frame.video_codec);self.assertFalse(frame.keyframe);self.assertEqual(frame.codec_id,82)

    def test_sdk_start_target_flags_route_using_frame_type(self):
        for magic in (START_MAGIC,TARGET_MAGIC):
            video=struct.pack('<8I',magic,1,123,17,1,1,5,0)+b'v'
            audio=struct.pack('<8I',magic,1,124,0,0,1,82,0)+b'a'
            frames=PacketDecoder('live').feed(video+audio)
            self.assertEqual([f.kind for f in frames],['video','audio'])
            self.assertTrue(frames[0].keyframe);self.assertEqual(frames[0].video_codec,'hevc')

    def test_sd_extended_header(self):
        raw=struct.pack('<6IB7x',VIDEO_MAGIC,2,123,0x4000,18,456,9)+b'vp'
        decoder=PacketDecoder('playback');self.assertFalse(decoder.feed(raw[:17]))
        frame=decoder.feed(raw[17:])[0]
        self.assertEqual((frame.pts_raw,frame.pts_extension,frame.frame_type,frame.sequence),(123,456,18,9))

    def test_sd_normal_header(self):
        frame=PacketDecoder('playback').feed(struct.pack('<4I',VIDEO_MAGIC,1,42,1)+b'x')[0]
        self.assertEqual(frame.video_codec,'h264');self.assertTrue(frame.keyframe)

    def test_bad_magic_and_size_fail_without_unbounded_buffer(self):
        for raw in (struct.pack('<6I',0,2,1,0,0,0),struct.pack('<6I',COMMAND_MAGIC,0xFFFFFFFF,1,0,0,0)):
            decoder=PacketDecoder('command')
            with self.assertRaises(ValueError):decoder.feed(raw)
            self.assertFalse(decoder.buffer)
            with self.assertRaises(ValueError):decoder.feed(b'')
        with self.assertRaises(ValueError):PacketDecoder('live').feed(struct.pack('<8I',VIDEO_MAGIC,0xFFFFFFFF,0,0,0,0,0,0))

    def test_ptz_stop_and_direction_bytes(self):
        self.assertEqual(ptz_payload('left'),bytes([3,8,0,0,0,0,3,0]))
        self.assertEqual(ptz_payload('stop',True),bytes([0,8,0,0,0,1,3,0]))

    def test_sd_date_layout_without_timezone_guess(self):
        start=datetime(2026,11,24,21,0,5)
        self.assertEqual(time_payload(start).hex(),'ea070b1800150005')
        self.assertEqual(len(sd_list_payload(start,start+timedelta(hours=1))),24)
        with self.assertRaises(ValueError):sd_list_payload(start,start)


class AccountTests(unittest.TestCase):
    def test_login_is_offline_and_password_not_plaintext(self):
        request=login_request('owner@example.test','synthetic-password',b'0'*16,'test-uuid',timestamp_ms=123)
        self.assertEqual(request.full_url,'https://birds-user.hapseemate.cn/user/loginUp')
        self.assertNotIn(b'synthetic-password',request.data)
        self.assertEqual(parse_qs(request.data.decode())['phoneUuid'],['test-uuid'])
        self.assertEqual(request.get_header('Appkey'),'com.dayunlinks.cloudbirds')

    def test_encrypt_aes_ecb_full_block_gets_full_padding_block(self):
        # A 16-byte password must add a second, full padding block.
        key=bytes.fromhex('2b7e151628aed2a6abf7158809cf4f3c')
        value='0123456789ABCDEF'
        encrypted=base64.b64decode(encrypt_web_password(value,key))
        from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
        dec=Cipher(algorithms.AES(key),modes.ECB()).decryptor()
        self.assertEqual(dec.update(encrypted)+dec.finalize(),value.encode()+b'\x10'*16)

    def test_encrypted_device_fields_decode_utf8_and_reject_corruption(self):
        key=b'0'*16
        encrypted=encrypt_web_password('TEST-camera-кириллица',key)
        self.assertEqual(decrypt_web_field(encrypted,key),'TEST-camera-кириллица')
        with self.assertRaises(ValueError):decrypt_web_field('not-base64',key)
        with self.assertRaises(ValueError):decrypt_web_field(base64.b64encode(b'bad').decode(),key)

    def test_device_list_uses_both_token_locations(self):
        request=devices_request('fake-account-token')
        self.assertEqual(request.get_header('Tk'),'fake-account-token')
        self.assertEqual(parse_qs(request.data.decode())['token'],['fake-account-token'])
        with self.assertRaises(ValueError):devices_request('')

if __name__=='__main__':unittest.main()
