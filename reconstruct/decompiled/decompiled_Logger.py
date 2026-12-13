# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Tools\\Logger.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import logging
from colorama import Fore, Back, Style
import colorama
from .Init_Settings import *
colorama.init(autoreset=True)
LOG_ICONS = {'DEBUG': '🔍', 'INFO': 'ℹ️', 'WARNING': '⚠️', 'ERROR': '❌', 'CRITICAL': '💥'}
LOG_COLORS = {'DEBUG': Fore.CYAN, 'INFO': Fore.WHITE, 'WARNING': Fore.YELLOW, 'ERROR': Fore.RED, 'CRITICAL': Fore.RED + Back.WHITE + Style.BRIGHT}
class CustomLogFormatter(logging.Formatter):
    def format(self, record):
        levelname = record.levelname
        icon = LOG_ICONS.get(levelname, '📝')
        record.levelname = f'{icon} {levelname}'
        color = LOG_COLORS.get(levelname, '')
        record.levelname = f'{color}{record.levelname}{Style.RESET_ALL}'
        original_msg = record.getMessage()
        message_color = LOG_COLORS.get(levelname, '')
        if message_color:
            if '喵' not in original_msg:
                record.msg = f"{message_color}{record.msg} {('喵' if Miao else '')}{Style.RESET_ALL}"
            else:
                record.msg = f'{message_color}{record.msg}{Style.RESET_ALL}'
        else:
            if '喵' not in original_msg:
                record.msg = f"{record.msg} {('喵' if Miao else '')}"
        return super().format(record)
def get_logger(name: str, level: int=logging.DEBUG) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(CustomLogFormatter('%(asctime)s | %(name)s | %(levelname)s | %(message)s', datefmt='%Y-%m-%d %H:%M:%S'))
        logger.addHandler(handler)
    return logger