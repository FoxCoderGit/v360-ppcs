"""Private subprocess bridge to PPCS ARM64; no TCP server and no secret argv."""
import os
from pathlib import Path
import select
import struct
import subprocess
import threading
import time


class PPCSBridge:
    def __init__(self, root='/opt/v360/runtime'):
        root=Path(root)
        environment={**os.environ,'LD_LIBRARY_PATH':str(root/'android/system/lib64'),
                     'ANDROID_ROOT':str(root/'android/system'),'cs2p2p_PPPP_LOG_OFF':'1'}
        self.process=subprocess.Popen([str(root/'tools/usr/bin/qemu-aarch64'),'-L',str(root/'android'),str(root/'bridge')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=environment,cwd=root,bufsize=0)
        self.lock=threading.Lock()
        self.session=None

    def _read(self, size, deadline):
        result=bytearray()
        while len(result)<size:
            remaining=deadline-time.monotonic()
            if remaining<=0 or not select.select([self.process.stdout],[],[],max(0,remaining))[0]:
                raise TimeoutError('PPCS bridge RPC deadline exceeded')
            chunk=os.read(self.process.stdout.fileno(),size-len(result))
            if not chunk:raise OSError('PPCS bridge exited')
            result.extend(chunk)
        return bytes(result)

    def call(self, operation, arg1=0, arg2=0, body=b'', timeout=20):
        if len(body)>1024*1024:raise ValueError('RPC body too large')
        with self.lock:
            deadline=time.monotonic()+timeout
            message=struct.pack('<IIII',operation,arg1&0xFFFFFFFF,arg2&0xFFFFFFFF,len(body))+body
            view=memoryview(message)
            while view:
                remaining=deadline-time.monotonic()
                if remaining<=0 or not select.select([],[self.process.stdin],[],max(0,remaining))[1]:
                    raise TimeoutError('PPCS bridge write deadline exceeded')
                count=os.write(self.process.stdin.fileno(),view[:4096]);view=view[count:]
            code,length=struct.unpack('<iI',self._read(8,deadline))
            if length>1024*1024:raise ValueError('Invalid PPCS bridge reply size')
            return code,self._read(length,deadline) if length else b''

    def version(self):return self.call(7)[0]
    def initialize(self, profile):return self.call(1,body=profile.encode()+b'\0')[0]

    def connect(self, did, profile, mode=1):
        first=did.encode()+b'\0'
        code,_=self.call(2,mode,len(first),first+profile.encode()+b'\0',timeout=45)
        if code>=0:self.session=code
        return code

    def read(self, channel, size, timeout_ms=1000):
        if self.session is None:raise ValueError('No PPCS session')
        if not 0<size<=1024*1024 or not 0<=timeout_ms<=30000:raise ValueError('Invalid PPCS read limit')
        return self.call(3,self.session,channel,struct.pack('<II',size,timeout_ms),timeout=timeout_ms/1000+5)

    def write(self, channel, data):
        if self.session is None:raise ValueError('No PPCS session')
        return self.call(4,self.session,channel,data)[0]

    def close(self):
        if self.process.poll() is None:
            try:
                if self.session is not None:self.call(5,self.session,timeout=3)
                self.call(6,timeout=3)
            except (OSError,ValueError):pass
            self.process.terminate()
            try:self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=3)
        for pipe in (self.process.stdin,self.process.stdout):pipe.close()

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
