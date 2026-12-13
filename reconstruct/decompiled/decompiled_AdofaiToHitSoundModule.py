# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\AdofaiToHitSoundModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
from Core import Parser, Scripter
from Core.AudioGenerator import AudioGenerator
from Tools.Logger import get_logger
from typing import List
class AdofaiToHitSoundModule:
    """AdofaiToHitSound核心功能模块"""
    def __init__(self):
        self.logger = get_logger('AdofaiToHitSound')
        self.audio_generator = AudioGenerator()
        self.logger.info('AdofaiToHitSoundModule初始化完成')
    def adofai_to_ks(self, file):
        """将Adofai关卡转换为KS时间列表"""
        self.logger.info(f'开始解析ADOFAI文件: {file}')
        DATA = Parser(file)()
        self.logger.info('成功解析ADOFAI文件')
        scripter = Scripter(DATA)
        self.logger.info('创建Scripter实例，准备提取KS时间')
        ks_data = scripter.get_ks()[0]
        self.logger.info(f'成功提取KS时间数据，共 {len(ks_data)} 个时间点')
        t = 0
        ks = []
        for i, (time, *_) in enumerate(ks_data):
            ks.append(t + time)
            t = ks[(-1)]
            if i % 100 == 0:
                self.logger.debug(f'处理KS时间点 {i + 1}/{len(ks_data)}，当前累积时间: {t:.2f}ms')
        self.logger.info(f'KS时间转换完成，共生成 {len(ks)} 个累积时间点')
        return ks
    def make(self, adofai_file_path, kick_sound_file='hit.wav', output_file=None):
        """生成音效文件"""
        try:
            self.logger.info(f'开始生成音效，输入文件: {adofai_file_path}')
            vibrations = self.adofai_to_ks(adofai_file_path)
            self.logger.info(f'成功获取振动时间数据，共 {len(vibrations)} 个振动点')
            if not output_file:
                output_file = os.path.join(os.path.dirname(adofai_file_path), f'ATW_{os.path.splitext(os.path.basename(adofai_file_path))[0]}.wav')
            self.logger.info(f'输出文件路径: {output_file}')
            self.logger.info('开始调用AudioGenerator.VibrationToWav生成音频')
            result = self.audio_generator.VibrationToWav(vibration_times=vibrations, kick_sound_file=kick_sound_file, output_file=output_file)
            self.logger.info(f'音频生成成功！文件已保存至: {output_file}')
            return [(result, output_file)]
        except Exception as e:
            self.logger.error(f'生成音频时出错: {str(e)}')
            raise Exception(f'生成音频时出错: {str(e)}')