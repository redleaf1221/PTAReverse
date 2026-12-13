# Entry.py —— 从 Entry.exe 里的引导脚本还原（Entry.pyc，203 字节）
#
# PyInstaller 的入口脚本就是这个，原样只有四行：
#   from UI import main
#   if __name__ == '__main__':
#       main()
#
# 运行：在本目录下 `python Entry.py`（需要能 import win32api / win32security /
# ntplib / ttkbootstrap / librosa 等，见 README）。

from UI import main

if __name__ == "__main__":
    main()
