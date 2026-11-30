"""Quiet Windows update notices; the persistent update card remains authoritative."""
import ctypes
import os
from ctypes import wintypes


def desktop_notice(window, title, message):
    if os.name != 'nt':return False
    try:
        class Notice(ctypes.Structure):
            _fields_=[('cbSize',wintypes.DWORD),('hWnd',wintypes.HWND),('uID',wintypes.UINT),
                      ('uFlags',wintypes.UINT),('uCallbackMessage',wintypes.UINT),('hIcon',wintypes.HICON),
                      ('szTip',wintypes.WCHAR*128),('dwState',wintypes.DWORD),('dwStateMask',wintypes.DWORD),
                      ('szInfo',wintypes.WCHAR*256),('uTimeout',wintypes.UINT),('szInfoTitle',wintypes.WCHAR*64),
                      ('dwInfoFlags',wintypes.DWORD),('guidItem',ctypes.c_ubyte*16),('hBalloonIcon',wintypes.HICON)]
        shell=ctypes.windll.shell32;user=ctypes.windll.user32
        shell.Shell_NotifyIconW.argtypes=[wintypes.DWORD,ctypes.POINTER(Notice)]
        user.LoadIconW.restype=wintypes.HICON
        user.LoadIconW.argtypes=[wintypes.HINSTANCE,ctypes.c_void_p]
        notice=Notice();notice.cbSize=ctypes.sizeof(Notice);notice.hWnd=window.winfo_id();notice.uID=1
        notice.uFlags=2|4;notice.hIcon=user.LoadIconW(None,ctypes.c_void_p(32512));notice.szTip='GuildSim Ret'
        if not shell.Shell_NotifyIconW(0,ctypes.byref(notice)):return False
        notice.uFlags=16;notice.szInfoTitle=title[:63];notice.szInfo=message[:255];notice.uTimeout=10000
        notice.dwInfoFlags=1|16
        shown=bool(shell.Shell_NotifyIconW(1,ctypes.byref(notice)))
        window.after(15000,lambda:shell.Shell_NotifyIconW(2,ctypes.byref(notice)))
        return shown
    except (AttributeError,OSError,ValueError):return False
