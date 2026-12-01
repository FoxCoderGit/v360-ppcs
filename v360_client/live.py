"""Bounded live sessions and reconnect loop for an explicitly selected camera."""
import time
from .native import PPCSBridge
from .protocol import (PacketDecoder,build_command,login_payload,live_payload,
                       DEVICE_LOGIN,LIVE_START,LIVE_STOP)


class LiveSession:
    def __init__(self,did,password,user_id,initialize_profile,device_profile,
                 resolution=2,video_timeout=20,bridge_factory=PPCSBridge,clock=time.monotonic):
        if video_timeout<=0:raise ValueError('Video timeout must be positive')
        self.did=did;self.password=password;self.user_id=user_id
        self.initialize_profile=initialize_profile;self.device_profile=device_profile
        self.resolution=resolution;self.video_timeout=video_timeout
        self.bridge_factory=bridge_factory;self.clock=clock;self.bridge=None

    def _write(self,command,payload):
        code=self.bridge.write(0,build_command(command,payload))
        if code<0:raise OSError('PPCS command write failed: '+str(code))

    def open(self):
        if self.bridge is not None:raise ValueError('Session already open')
        self.bridge=self.bridge_factory()
        try:
            code=self.bridge.initialize(self.initialize_profile)
            if code!=0:raise OSError('PPCS initialization failed: '+str(code))
            code=self.bridge.connect(self.did,self.device_profile,mode=1)
            if code<0:raise OSError('PPCS connect failed: '+str(code))
            self._write(DEVICE_LOGIN,login_payload(self.password,self.user_id))
            decoder=PacketDecoder('command');deadline=self.clock()+15
            while self.clock()<deadline:
                code,data=self.bridge.read(0,4096,500)
                if code not in (0,-3):raise OSError('PPCS login read failed: '+str(code))
                for response in decoder.feed(data):
                    if response.command==DEVICE_LOGIN and response.payload:
                        if response.payload[0]!=0:
                            raise PermissionError('Device login rejected: '+str(response.payload[0]))
                        self._write(LIVE_START,live_payload(self.resolution,2,0,self.user_id))
                        return self
            raise TimeoutError('Device login response timed out')
        except BaseException:
            self.close();raise

    def frames(self,stop_event):
        if self.bridge is None:raise ValueError('Session is not open')
        decoder=PacketDecoder('live');ready=False;last_video=self.clock()
        while not stop_event.is_set():
            code,data=self.bridge.read(2,65536,500)
            if code not in (0,-3):raise OSError('PPCS media read failed: '+str(code))
            for frame in decoder.feed(data):
                if frame.kind=='video':
                    if frame.camera_index not in (None,0):continue
                    if not ready:
                        if not frame.keyframe or frame.video_codec is None:continue
                        ready=True
                    last_video=self.clock()
                if ready:yield frame
            if self.clock()-last_video>=self.video_timeout:
                raise TimeoutError('No decodable video frames within deadline')

    def close(self):
        if self.bridge is not None:
            try:
                try:self._write(LIVE_STOP,b'\0'*4)
                except (OSError,ValueError):pass
            finally:
                try:self.bridge.close()
                finally:self.bridge=None

    def __enter__(self):return self.open()
    def __exit__(self,*args):self.close()


def watch(session_factory,stop_event,on_frame,on_status=lambda state,detail:None):
    """Fresh process/decoder per retry. Exceptions in consumers stay visible.

    Retry waits are interruptible. Only media failures are retried; callback
    errors are propagated rather than silently swallowed as camera outages.
    """
    delay=2
    while not stop_event.is_set():
        session=session_factory();error=None;frames=None;started=time.monotonic()
        try:
            try:
                session.open();frames=iter(session.frames(stop_event))
            except (OSError,ValueError) as exc:error=exc
            if error is None:
                on_status('connected','Device login confirmed; waiting for keyframe')
                while not stop_event.is_set():
                    try:frame=next(frames)
                    except StopIteration:break
                    except (OSError,ValueError) as exc:error=exc;break
                    on_frame(frame)
        finally:session.close()
        if stop_event.is_set():break
        if time.monotonic()-started>=60:delay=2
        on_status('reconnecting',type(error).__name__+': '+str(error) if error else 'Media stream ended')
        if stop_event.wait(delay):break
        delay=min(delay*2,60)
