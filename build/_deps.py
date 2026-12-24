# Every module the external app/*.py may import. Listed here so PyInstaller bundles them into the launcher EXE.
# Extra stdlib modules are included on purpose so that future code-only updates can use them without rebuilding the EXE.
import asyncio, base64, bisect, collections, concurrent.futures, csv, ctypes, ctypes.wintypes, dataclasses, datetime  # noqa
import email, functools, glob, gzip, hashlib, heapq, http.client, importlib, io, itertools, json  # noqa
import logging, math, os, pathlib, queue, random, re, shutil, sqlite3, ssl, statistics, string  # noqa
import struct, subprocess, sys, tempfile, textwrap, threading, time, traceback, typing, unicodedata, secrets  # noqa
import urllib.parse, urllib.request, uuid, weakref, zipfile, zlib, py_compile, ast, xml.etree.ElementTree  # noqa
import html, html.parser, http.cookiejar, http.cookies, platform, copy, binascii, socket, urllib.error, shlex  # noqa  (V0.3.88 IG 用到 html)
import hmac  # noqa  (V0.4.87 🚦 效能調度的公版客戶端 sched_client.py 用到。舊的 EXE 也有：secrets 一載入就會 import hmac，而 V0.4.79 起程式就在用 secrets；concurrent.futures → multiprocessing.connection 也會帶進來)
from PySide6 import QtCore, QtGui, QtWidgets, QtMultimedia, QtMultimediaWidgets, QtNetwork, QtSvg  # noqa
try:
    import telethon, telethon.sessions, telethon.errors  # noqa: F401  (V0.4.14 Telegram 登入版下載；啟動器第 4 版起)
except ImportError:
    pass
try:
    import certifi  # noqa: F401  (V0.3.36 雲端更新：GitHub 的根憑證，Windows 憑證庫沒有時用)
except ImportError:
    pass
