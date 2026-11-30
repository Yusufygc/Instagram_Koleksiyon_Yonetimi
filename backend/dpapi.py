"""Windows Veri Koruma API'si (DPAPI). Şifre anahtarını Windows, oturum açmış
kullanıcıya bağlı olarak yönetir; uygulamanın saklayacağı bir anahtar yoktur."""

import ctypes
import sys
from ctypes import wintypes

_UI_FORBIDDEN = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def protect(data: bytes) -> bytes:
    return _call("CryptProtectData", data)


def unprotect(data: bytes) -> bytes:
    return _call("CryptUnprotectData", data)


def _call(name, data):
    if sys.platform != "win32":
        raise OSError("DPAPI yalnızca Windows'ta kullanılabilir")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]

    buffer = ctypes.create_string_buffer(data, len(data))
    source = _Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))
    result = _Blob()
    # İki işlevin parametre sırası aynıdır; kullanılmayanlar boş geçilir.
    if not getattr(crypt32, name)(ctypes.byref(source), None, None, None, None,
                                  _UI_FORBIDDEN, ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel32.LocalFree(result.data)
