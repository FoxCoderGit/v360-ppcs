"""Offline codecs reconstructed from V360 Pro 7.2.4 Java SDK.

These are application packets carried inside PPCS channels, not TCP/UDP
PPCS transport packets. Importing this module never opens a connection.
"""
from dataclasses import dataclass
from datetime import datetime
import struct

COMMAND_MAGIC = 0x76768888
VIDEO_MAGIC = 0x19860FF1
AUDIO_MAGIC = 0x19860FF2
START_MAGIC = 0x19860518
TARGET_MAGIC = 0x19860520
MAX_FRAME = 10 * 1024 * 1024 - 1
MAX_COMMAND = 1024 * 1024
LIVE_START, LIVE_STOP, AUDIO_START, AUDIO_STOP, DEVICE_LOGIN = 1, 3, 4, 5, 16
SD_GET_RECORD, SD_LIST, SD_PLAY, LED_GET, LED_SET, PTZ = 786, 792, 794, 1289, 1291, 4097


def u32(value):
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
        raise ValueError('Expected unsigned 32-bit integer')
    return value


def build_command(command, payload=b'', channel_index=0):
    if not isinstance(payload, bytes) or len(payload) > MAX_COMMAND:
        raise ValueError('Invalid command payload')
    if type(channel_index) is not int or not 0 <= channel_index <= 255:
        raise ValueError('Invalid logical camera index')
    return struct.pack('<IIII B7x', COMMAND_MAGIC, len(payload), u32(command), 0, channel_index)+payload


def login_payload(password, user_id):
    """Device password, distinct from the cloud account password. Never logs it."""
    encoded = password.encode('utf-8')
    if not encoded or len(encoded) > 64 or b'\0' in encoded:
        raise ValueError('Device password must occupy 1..64 UTF-8 bytes')
    return encoded.ljust(64,b'\0') + b'\0'*4 + struct.pack('<I',u32(user_id))


def live_payload(resolution=2, stream_type=2, camera_channel=0, user_id=0):
    if type(resolution) is not int or resolution not in range(4):
        raise ValueError('Resolution must be 0=ultra, 1=high, 2=middle, 3=low')
    if type(stream_type) is not int or stream_type not in (0,1,2):
        raise ValueError('Stream type must be 0=video, 1=audio, 2=both')
    data=bytearray(struct.pack('<III8x',resolution,stream_type,u32(camera_channel)))
    struct.pack_into('<H',data,18,u32(user_id)&0xFFFF)
    return bytes(data)


def ptz_payload(direction, vehicle=False, speed=3):
    directions={'stop':0,'up':1,'down':2,'left':3,'left_up':4,'left_down':5,
                'right':6,'right_up':7,'right_down':8}
    if direction not in directions or type(speed) is not int or not 0 <= speed <= 255:
        raise ValueError('Invalid PTZ operation')
    return bytes((directions[direction],8,0,0,0,int(bool(vehicle)),speed,0))


def time_payload(value, weekday=0):
    """Wall-clock struct only; camera timezone/weekday convention need validation."""
    if not isinstance(value,datetime) or type(weekday) is not int or not 0 <= weekday <= 6:
        raise ValueError('Invalid camera date')
    return struct.pack('<H6B',value.year,value.month,value.day,weekday,value.hour,value.minute,value.second)


def sd_list_payload(start, end, camera_channel=0):
    if end <= start:
        raise ValueError('SD range must end after it starts')
    return struct.pack('<I',u32(camera_channel))+time_payload(start)+time_payload(end)+b'\0'*4


@dataclass(frozen=True)
class Command:
    command: int
    camera_index: int
    payload: bytes


@dataclass(frozen=True)
class Frame:
    kind: str
    pts_raw: int
    frame_type: int
    payload: bytes
    codec_id: int | None = None
    sequence: int | None = None
    online_count: int | None = None
    camera_index: int | None = None
    pts_extension: int | None = None

    @property
    def video_codec(self):
        if self.kind != 'video':return None
        return 'h264' if self.frame_type in (1,2,3) else 'hevc' if self.frame_type in (17,18,19) else None

    @property
    def keyframe(self):
        return self.kind=='video' and self.frame_type in (1,17)


class PacketDecoder:
    """Bounded fragment reassembly AFTER PPCS_Read, for one PPCS channel.

    On corruption the caller must close/reset the transport; do not scan for
    a magic inside compressed data. PTS values remain raw, without guessing units.
    """
    def __init__(self, channel):
        if channel not in ('command','live','playback'):raise ValueError('Unknown channel')
        self.channel=channel
        self.buffer=bytearray()
        self.failed=False

    def feed(self, chunk):
        if self.failed:raise ValueError('Decoder must be reset after malformed input')
        if not isinstance(chunk,bytes) or len(chunk)>1024*1024:
            raise ValueError('Feed bytes in chunks of at most 1 MiB')
        self.buffer.extend(chunk)
        result=[]
        try:
            while True:
                header=24 if self.channel=='command' else 32 if self.channel=='live' else 16
                if len(self.buffer)<header:break
                if self.channel=='command':
                    magic,length,command,_reserved,camera=struct.unpack_from('<IIIIB',self.buffer)
                    if magic!=COMMAND_MAGIC or length>MAX_COMMAND:raise ValueError('Invalid command header')
                    if len(self.buffer)<header+length:break
                    result.append(Command(command,camera,bytes(self.buffer[header:header+length])))
                else:
                    magic,length,pts,frame_type=struct.unpack_from('<IIII',self.buffer)
                    if magic not in (VIDEO_MAGIC,AUDIO_MAGIC,START_MAGIC,TARGET_MAGIC) or length<=0 or length>MAX_FRAME:
                        raise ValueError('Unsupported or invalid media header')
                    # Current SDK routes its START/TARGET live frames by
                    # VFrameType: 0 is audio; nonzero is video. Legacy
                    # explicit video/audio frame flags remain supported.
                    kind=('video' if frame_type else 'audio') if magic in (START_MAGIC,TARGET_MAGIC) else ('video' if magic==VIDEO_MAGIC else 'audio')
                    ext=None;sequence=None;online=None;codec=None;camera=None
                    if self.channel=='live':
                        sequence,online,codec=struct.unpack_from('<III',self.buffer,16)
                        camera=self.buffer[29]
                    elif frame_type==0x4000:
                        header=32
                        if len(self.buffer)<header:break
                        frame_type,ext=struct.unpack_from('<II',self.buffer,16)
                        sequence=self.buffer[24]
                    elif frame_type==0x3000:frame_type=0
                    if len(self.buffer)<header+length:break
                    result.append(Frame(kind,pts,frame_type,bytes(self.buffer[header:header+length]),codec,sequence,online,camera,ext))
                del self.buffer[:header+length]
        except ValueError:
            self.failed=True;self.buffer.clear();raise
        return result
