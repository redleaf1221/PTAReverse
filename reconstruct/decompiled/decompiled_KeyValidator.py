# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Tools\\KeyValidator.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import win32api
import win32security
import ntplib
from datetime import datetime
import logging
import sys
from colorama import Fore, Back, Style, init
init(autoreset=True)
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
            record.msg = f'{message_color}{record.msg}{Style.RESET_ALL}'
        else:
            record.msg = f'{record.msg}'
        return super().format(record)
def get_logger(name: str, level: int=logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(CustomLogFormatter('%(asctime)s | %(name)s | %(levelname)s | %(message)s', datefmt='%Y-%m-%d %H:%M:%S'))
        logger.addHandler(handler)
    return logger
logger: logging.Logger = get_logger('KeyValidator', logging.INFO)
class Tools:
    @staticmethod
    def decrypt(text: str, offset: int) -> str:
        """\n        对文本进行unicode码偏移解密\n        """
        return ''.join((chr(ord(c) - offset) for c in text))
    @staticmethod
    def get_sid() -> str:
        """\n        获取用户SID\n        """
        username = win32api.GetUserName()
        domain = win32api.GetComputerName()
        sid = win32security.LookupAccountName(domain, username)[0]
        return win32security.ConvertSidToStringSid(sid)
    @staticmethod
    def get_ntp_time() -> int:
        """\n        获取NTP时间\n        """
        NTP_servers = ['time.windows.com', 'time.apple.com', 'pool.ntp.org', 'ntp.tencent.com']
        client = ntplib.NTPClient()
        for server in NTP_servers:
            try:
                response = client.request(server)
                return int(response.tx_time)
            except:
                pass
            else:
                pass
        raise ConnectionError('无法连接NTP服务器')
    @staticmethod
    def save_key(key: str, path: str) -> None:
        # irreducible cflow, using cdg fallback
        """\n        保存密钥到文件\n        """
        # ***<module>.Tools.save_key: Failure: Compilation Error
        with open(path, 'w') as f:
            f.write(key)
                    except Exception as e:
                            raise Exception(f'保存密钥到文件 {path} 时出错: {e}')
                                    pass
    @staticmethod
    def load_key(path: str) -> str:
        # irreducible cflow, using cdg fallback
        """\n        从文件加载密钥\n        """
        # ***<module>.Tools.load_key: Failure: Compilation Error
        with open(path, 'r') as f:
            return f.read().strip()
                    except Exception as e:
                            return '' % (None, e)
class Key:
    def __init__(self, data: dict) -> None:
        self.vp = data.get('vp', 0)
        self.created_time = data.get('created_time', 0)
        self.app_id = data.get('app_id', '')
        self.username = data.get('username', '')
        self.etn = data.get('etn', False)
class Verify:
    logger.info('欢迎使用PTA密钥验证工具')
    app_id = 'phiratoadofai'
    key_path = 'pta_key.txt'
    def __init__(self, root=None, save_key: bool=True) -> None:
        self.error_message = ''
        self.key_info = Key({})
        self.save_key = save_key
        self.root = root
        self
        self.key = Tools.load_key(self.key_path)
        if not self.key:
            logger.warning('未找到密钥文件')
            self.key = input('请输入密钥(为空退出): ')
        if not self.key:
            logger.error('未输入密钥，程序退出')
            sys.exit(0)
    def get_state(self) -> bool:
        if self.verify():
            if self.save_key:
                Tools.save_key(self.key, self.key_path)
                logger.info('密钥验证成功 已保存密钥文件')
                return True
            else:
                logger.info('密钥验证成功(参数设置为不保存密钥文件)')
                return True
        else:
            logger.error('密钥验证失败')
            Tools.save_key('', self.key_path)
            return False
    def verify(self) -> bool:
        # irreducible cflow, using cdg fallback
        # ***<module>.Verify.verify: Failure: Compilation Error
        vp = 0
        created_time = 0
        username = ''
        id = ''
        etn = False
        for _ in range(10):
                logger.debug(f'possible second_checkcode: {_}')
                second_decrypted = None
                second_checkcode = None
                for offset in range(10):
                            temp_decrypted = Tools.decrypt(self.key, offset)
                            if temp_decrypted.endswith(f'#{offset}'):
                                second_decrypted = temp_decrypted[:(-2)]
                                second_checkcode = offset
                                    break
                        if second_decrypted is None:
                            self.error_message = '无法解密第二层加密'
                            continue
                        else:
                            expected_second_checkcode = sum((ord(c) for c in second_decrypted)) % 10
                            if expected_second_checkcode != second_checkcode:
                                self.error_message = f'第二层校验码验证失败：期望{expected_second_checkcode}，实际{second_checkcode}'
                                continue
                            else:
                                second_parts = second_decrypted.split('#')
                                if len(second_parts) < 3:
                                    self.error_message = '第二层内容格式错误'
                                    continue
                                else:
                                    first_encrypted = second_parts[0]
                                    id = second_parts[1]
                                    username = second_parts[2]
                                    first_decrypted = None
                                    first_checkcode = None
                                    for offset in range(10):
                                        pass
                                logger.debug(f'possible first_checkcode: {offset}')
                                    temp_decrypted = Tools.decrypt(first_encrypted, offset)
                                    if temp_decrypted.endswith(f'#{offset}'):
                                        first_decrypted = temp_decrypted[:(-2)]
                                        first_checkcode = offset
                                            break
                                if first_decrypted is None:
                                    self.error_message = '无法解密第一层加密'
                                    continue
                                else:
                                    expected_first_checkcode = sum((ord(c) for c in first_decrypted)) % 10
                                    if expected_first_checkcode != first_checkcode:
                                        self.error_message = f'第一层校验码验证失败：期望{expected_first_checkcode}，实际{first_checkcode}'
                                        continue
                                    else:
                                        first_parts = first_decrypted.split('#')
                                        if len(first_parts) < 2:
                                            self.error_message = '第一层内容格式错误'
                                            continue
                                        else:
                                            mixed_part = first_parts[0]
                                            vp = int(first_parts[1])
                                            if len(mixed_part) % 2 != 0:
                                                self.error_message = '混合部分格式错误'
                                                continue
                                            else:
                                                numbers = mixed_part[::2]
                                                letters = mixed_part[1::2]
                                                expected_letters = ''.join((chr(int(n) + ord('a')) for n in numbers))
                                                expected_letters = expected_letters[::(-1)]
                                                if letters != expected_letters:
                                                    self.error_message = '字母数字转换验证失败'
                                                    continue
                                                else:
                                                    date_part = numbers[::2]
                                                    if len(date_part) != 8:
                                                        self.error_message = '日期部分格式错误'
                                                        continue
                                    year = int(date_part[:4])
                                    month = int(date_part[4:6])
                                    day = int(date_part[6:8])
                                    generation_date = int(datetime(year, month, day).timestamp())
                                    created_time = generation_date
                                        logger.debug(f'part_number: {numbers}')
                                        logger.debug(f'part_letters: {letters}')
                                        logger.debug(f'part_number_date: {date_part}')
                                        logger.debug(f'id: {id}')
                                        logger.debug(f'username: {username}')
                                        ntp_time = Tools.get_ntp_time()
                                        if ntp_time > created_time + vp * 24 * 60 * 60:
                                            self.error_message = '密钥已过期'
                                            if id != self.app_id:
                                                self.error_message = '产品id验证失败'
                                                if username != Tools.get_sid() and username != 'public':
                                                    self.error_message = '用户sid验证失败'
                                                    etn = True
                    self.key_info = Key(data={'vp': vp, 'created_time': created_time, 'app_id': id, 'username': username, 'etn': etn})
                    return etn
                                        pass
                                                pass
                                        except ValueError:
                                            self.error_message = '日期解析错误'
                        except Exception as e:
                                self.error_message = f'验证过程中发生错误：{str(e)}'
                                    return False
                                    pass