"""Memory for secrets: locked, kept out of core dumps, wiped on release.

SecureBuffer gives numpy views onto an anonymous memory mapping that is
  * locked in RAM with mlock (never written to swap),
  * marked MADV_DONTDUMP (left out of core dumps),
  * overwritten with zeros by memset when wiped, then checked to be zero.
Process-wide hardening: core dumps off everywhere; on Linux the process is marked non-dumpable (blocks ptrace by
other users) and secret pages are left out of core dumps; on macOS, which has neither call, debuggers are refused
(PT_DENY_ATTACH). Other systems get core dumps off only.
Limits that Python cannot remove are listed in the textbook (Section 8): transient Python integers and
numpy temporaries outside these buffers are freed but not overwritten.
"""
import ctypes, ctypes.util, mmap, resource, sys
import numpy as np

_libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
_libc.mlock.argtypes = _libc.munlock.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
_libc.madvise.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
MADV_DONTDUMP, PR_SET_DUMPABLE, PT_DENY_ATTACH = 16, 4, 31   # Linux, Linux, macOS values
LINUX, MACOS = sys.platform.startswith("linux"), sys.platform == "darwin"

def harden_process():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if LINUX:
        _libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)
    elif MACOS:
        _libc.ptrace(PT_DENY_ATTACH, 0, None, 0)

class SecureBuffer:
    PAGE = mmap.PAGESIZE

    def __init__(self, nbytes):
        self.n = max(1, int(nbytes))
        self.size = -(-self.n // self.PAGE) * self.PAGE
        self.mm = mmap.mmap(-1, self.size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
        ref = ctypes.c_char.from_buffer(self.mm); self.addr = ctypes.addressof(ref); del ref
        self.locked = _libc.mlock(self.addr, self.size) == 0
        if LINUX:                                          # MADV_DONTDUMP exists only on Linux
            _libc.madvise(self.addr, self.size, MADV_DONTDUMP)
        self.alive = True

    def view(self, dtype, shape, offset=0):
        count = int(np.prod(shape))
        return np.frombuffer(self.mm, dtype=dtype, count=count, offset=offset).reshape(shape)

    def wipe(self):
        if not self.alive:
            return True
        ctypes.memset(self.addr, 0, self.size)
        clean = not any(self.mm[:])                        # verify every byte is zero
        _libc.munlock(self.addr, self.size)
        self.alive = False
        try:
            self.mm.close()
        except BufferError:                                # a numpy view still exists: memory stays zeroed
            pass
        return clean

    def __enter__(self): return self
    def __exit__(self, *exc): self.wipe()

def secure_array(dtype, shape):
    """A zero-filled numpy array living in its own SecureBuffer; returns (array, buffer)."""
    buf = SecureBuffer(np.dtype(dtype).itemsize * int(np.prod(shape)))
    return buf.view(dtype, shape), buf
