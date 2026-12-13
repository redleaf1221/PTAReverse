# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Tools\\SettingsManager.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import json
import logging
import os
from .Init_Settings import *
from .Logger import get_logger
logger: logging.Logger = get_logger('设置')
SETTINGS_FILE = 'pta_settings.json'
DEFAULT_SETTINGS = {'version': '3.0', 'theme': 'darkly', 'output_dir': os.path.join(os.path.expanduser('~'), 'PhiraToAdofai_Output'), 'default_bpm': 120, 'default_accuracy': 0.1}
class SettingsManager:
    _instance = None
    _initialized = False
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingsManager, cls).__new__(cls)
        return cls._instance
    def __init__(self) -> None:
        if SettingsManager._initialized:
            return
        else:
            self.settings = {}
            self.load_settings()
            SettingsManager._initialized = True
    def load_settings(self) -> None:
        """加载设置"""
        logger.info('加载设置')
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
            for key, default_value in DEFAULT_SETTINGS.items():
                if key not in self.settings:
                    self.settings[key] = default_value
            logger.info('设置加载成功')
        except FileNotFoundError:
            logger.error('设置文件未找到')
        except json.JSONDecodeError:
            logger.error('设置文件格式错误')
        except Exception as e:
            logger.error(f'加载设置时发生未知错误: {e}')
        else:
            return
        self.settings = DEFAULT_SETTINGS.copy()
        logger.info('使用默认设置')
        self.save_settings()
    def save_settings(self) -> None:
        """保存设置"""
        logger.info('💾 保存设置')
        try:
            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4, ensure_ascii=False)
            logger.info('设置保存成功')
        except PermissionError as e:
            logger.error(f'保存设置时权限错误: {e}')
        except IOError as e:
            logger.error(f'保存设置时IO错误: {e}')
        except Exception as e:
            logger.error(f'保存设置时发生未知错误: {e}')
sm = SettingsManager()