"""Files accessibility is opt-in. Transport snapshots over a private socketpair."""
import os, socket, subprocess, time
from pathlib import Path

HERE=Path(__file__).resolve().parent

class Access:
    def __init__(self, pid):
        self.pid=pid
        self.child=None
        self.previous=None
        self.next_check=0
        self.last_active=None
        self.frame=None

    def close(self):
        if self.child:
            self.sender.close()
            try: self.child.wait(timeout=.4)
            except subprocess.TimeoutExpired:
                self.child.terminate()
                self.child.wait(timeout=1)
        self.child=None
        self.previous=None
        if self.frame:
            self.frame.display.close()
            self.frame=None

    def publish(self, text):
        from frame import Frame, error
        now=time.monotonic()
        if self.child and self.child.poll() is not None: self.close()
        if self.frame is None: self.frame=Frame(self.pid)
        try:
            if now>=self.next_check:
                win=self.frame.window or self.frame.find()
                prop=self.frame.root.get_full_property(self.frame.display.intern_atom('_NET_ACTIVE_WINDOW'),0)
                self.last_active=bool(prop and prop.value[0]==win.id)
                self.next_check=now+.1
        except (ValueError,error.XError,IndexError): return
        if not self.child:
            sender,receiver=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
            with receiver:
                try: self.child=subprocess.Popen([str(HERE/'cove-access')],stdin=receiver)
                except OSError:
                    sender.close()
                    raise
            self.sender=sender
        payload=('1' if self.last_active else '0')+text
        if self.previous==payload: return
        try:
            self.sender.send(payload.encode(),socket.MSG_DONTWAIT)
            self.previous=payload
        except BlockingIOError: pass

def toggle():
    from core import read_settings,save_setting
    save_setting(56,1-read_settings()[56])

if __name__=='__main__': toggle()
