"""Failure-path tests for fresh sessions, deadlines and keyframe recovery."""
from pathlib import Path
import struct
import sys
import threading
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from v360_client.live import LiveSession,watch
from v360_client.protocol import build_command,START_MAGIC

def packet(kind,payload=b'x'):
    return struct.pack('<8I',START_MAGIC,len(payload),1795536417,kind,1,1,82,0)+payload

class Bridge:
    def __init__(self,login=0,media=()):
        self.login=login;self.media=list(media);self.closed=False;self.writes=[]
    def initialize(self,*args):return 0
    def connect(self,*args,**kwargs):return 1
    def write(self,channel,data):self.writes.append(data);return len(data)
    def read(self,channel,*args):
        return (0,build_command(16,bytes([self.login]))) if channel==0 else (0,self.media.pop(0)) if self.media else (-3,b'')
    def close(self):self.closed=True

def session(bridge,**kwargs):
    return LiveSession('TEST','not-a-secret',1,'test','test',bridge_factory=lambda:bridge,**kwargs)

class LiveTests(unittest.TestCase):
    def test_login_rejected_closes_transport(self):
        bridge=Bridge(login=1)
        with self.assertRaises(PermissionError):session(bridge).open()
        self.assertTrue(bridge.closed)

    def test_audio_and_delta_frames_wait_for_keyframe(self):
        bridge=Bridge(media=[packet(0)+packet(2)+packet(1)+packet(0)])
        stream=session(bridge).open();frames=stream.frames(threading.Event())
        self.assertTrue(next(frames).keyframe)
        self.assertEqual(next(frames).kind,'audio')
        stream.close();self.assertTrue(bridge.closed)

    def test_audio_only_does_not_hide_video_timeout(self):
        bridge=Bridge(media=[packet(0)]*10);now=[0]
        def clock():now[0]+=1;return now[0]
        stream=session(bridge,clock=clock,video_timeout=3).open()
        with self.assertRaises(TimeoutError):next(stream.frames(threading.Event()))
        stream.close()

    def test_retry_uses_fresh_session_and_decoder(self):
        stop=threading.Event();bridges=[];states=[]
        def factory():
            bridge=Bridge(media=[b'bad header'*4] if not bridges else [packet(2)+packet(1)])
            bridges.append(bridge);return session(bridge)
        class ImmediateRetry:
            def is_set(self):return stop.is_set()
            def wait(self,seconds):return stop.is_set()
        received=[]
        def consumer(frame):received.append(frame);stop.set()
        watch(factory,ImmediateRetry(),consumer,lambda state,detail:states.append(state))
        self.assertEqual(len(bridges),2);self.assertTrue(all(b.closed for b in bridges))
        self.assertEqual(len(received),1);self.assertTrue(received[0].keyframe)
        self.assertIn('reconnecting',states)

    def test_consumer_error_is_not_reported_as_camera_outage(self):
        bridge=Bridge(media=[packet(1)])
        def consumer(frame):raise RuntimeError('Consumer failed')
        with self.assertRaisesRegex(RuntimeError,'Consumer failed'):
            watch(lambda:session(bridge),threading.Event(),consumer)
        self.assertTrue(bridge.closed)

if __name__=='__main__':unittest.main()
