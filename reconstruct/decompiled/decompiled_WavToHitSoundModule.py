# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\WavToHitSoundModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import numpy as np
import soundfile as sf
from scipy.signal import resample, butter, lfilter
from Tools.Logger import get_logger
from typing import Tuple, List, Dict
class WavToHitSoundModule:
    """WavToHitSound核心功能模块"""
    def __init__(self):
        self.logger = get_logger('WavToHitSound')
        self.logger.info('WavToHitSoundModule初始化完成')
    def extract_dense_vibrations(self, input_file, min_amplitude=0.001):
        """提取音频中的密集振动点"""
        self.logger.info(f'开始提取音频振动点，文件: {input_file}')
        data, sample_rate = sf.read(input_file)
        self.logger.info(f'音频加载成功，采样率: {sample_rate}Hz, 通道数: {data.ndim}')
        if data.ndim > 1:
            self.logger.info('转换为单声道')
            data = data.mean(axis=1)
        self.logger.info(f'开始提取振动点，最小振幅阈值: {min_amplitude}')
        vibration_indices = np.where(np.abs(data) > min_amplitude)[0]
        vibration_times = vibration_indices / sample_rate
        vibration_amplitudes = data[vibration_indices]
        self.logger.info(f'振动点提取完成，共 {len(vibration_times)} 个振动点')
        return ((vibration_times, vibration_amplitudes), sample_rate)
    def resample_audio(self, data, original_rate, target_rate):
        """重采样音频"""
        self.logger.info(f'开始重采样音频，原始采样率: {original_rate}Hz, 目标采样率: {target_rate}Hz')
        num_samples = int(len(data) * target_rate / original_rate)
        self.logger.debug(f'重采样前样本数: {len(data)}, 重采样后样本数: {num_samples}')
        resampled_data = resample(data, num_samples)
        self.logger.info('音频重采样完成')
        return resampled_data
    def apply_eq(self, audio, sample_rate, low_gain=1.0, high_gain=1.0):
        """应用均衡器"""
        self.logger.info(f'开始应用均衡器，低频增益: {low_gain}, 高频增益: {high_gain}')
        def lowpass_filter(data, cutoff, sample_rate, order=5):
            nyquist = 0.5 * sample_rate
            normal_cutoff = cutoff / nyquist
            b, a = butter(order, normal_cutoff, btype='low', analog=False)
            return lfilter(b, a, data)
        def highpass_filter(data, cutoff, sample_rate, order=5):
            nyquist = 0.5 * sample_rate
            normal_cutoff = cutoff / nyquist
            b, a = butter(order, normal_cutoff, btype='high', analog=False)
            return lfilter(b, a, data)
        low_cutoff = 200
        high_cutoff = 2000
        self.logger.debug(f'低频截止频率: {low_cutoff}Hz, 高频截止频率: {high_cutoff}Hz')
        low_freq = lowpass_filter(audio, low_cutoff, sample_rate)
        self.logger.debug('低频滤波完成')
        high_freq = highpass_filter(audio, high_cutoff, sample_rate)
        self.logger.debug('高频滤波完成')
        low_freq *= low_gain
        high_freq *= high_gain
        self.logger.debug('应用增益调整')
        self.logger.info('均衡器应用完成')
        return low_freq + high_freq
    def generate_high_fidelity_audio(self, vibration_data, kick_sound_file, output_file='output.wav', output_sample_rate=44100, normalize=True, volume_scale=1):
        """生成高保真音频"""
        try:
            self.logger.info(f'开始生成高保真音频，输出文件: {output_file}')
            self.logger.info(f'开始加载踢音样本: {kick_sound_file}')
            kick_data, kick_rate = sf.read(kick_sound_file)
            self.logger.info(f'踢音样本加载成功，采样率: {kick_rate}Hz, 通道数: {kick_data.ndim}')
            if kick_data.ndim > 1:
                self.logger.info('将踢音样本转换为单声道')
                kick_data = kick_data.mean(axis=1)
            if kick_rate != output_sample_rate:
                self.logger.info(f'重采样踢音样本从 {kick_rate}Hz 到 {output_sample_rate}Hz')
                kick_data = self.resample_audio(kick_data, kick_rate, output_sample_rate)
            times, amps = vibration_data
            self.logger.info(f'开始生成音频，共 {len(times)} 个振动点')
            total_duration = np.max(times)
            total_samples = int(total_duration * output_sample_rate) + len(kick_data)
            audio_buffer = np.zeros(total_samples, dtype=np.float32)
            self.logger.info(f'创建音频缓冲区，总时长: {total_duration:.2f}秒, 样本数: {total_samples}')
            for idx, (t, amp) in enumerate(zip(times, amps)):
                pos = int(t * output_sample_rate)
                end = pos + len(kick_data)
                if end <= total_samples:
                    scaled_kick = kick_data * amp * volume_scale
                    audio_buffer[pos:end] += scaled_kick
                if idx % 1000 == 0:
                    self.logger.debug(f'处理第 {idx + 1}/{len(times)} 个振动点')
            self.logger.info('踢音叠加完成')
            if normalize:
                self.logger.info('开始归一化处理')
                peak = np.max(np.abs(audio_buffer))
                if peak > 0:
                    audio_buffer /= peak * 1.05
                    self.logger.debug(f'归一化完成，峰值: {peak}')
                else:
                    self.logger.debug('音频峰值为0，跳过归一化')
            self.logger.info(f'开始保存音频文件到: {output_file}')
            sf.write(output_file, audio_buffer, output_sample_rate)
            duration = len(audio_buffer) / output_sample_rate
            result = f'音频已保存为 {output_file}({len(times)}次振动,音频时长约 {duration:.2f}秒)'
            self.logger.info(result)
            return result
        except Exception as e:
            self.logger.error(f'生成高保真音频时出错: {str(e)}')
            raise Exception(f'生成高保真音频时出错: {str(e)}')
    def make(self, wav_file_path, kick_sound_file='hit.wav', output_file=None, create_level=False, min_amplitude=0.001):
        """生成音效文件"""
        try:
            self.logger.info(f'开始生成音效文件，输入文件: {wav_file_path}')
            if not output_file:
                output_file = os.path.join(os.path.dirname(wav_file_path), f'WTH_{os.path.splitext(os.path.basename(wav_file_path))[0]}.wav')
            self.logger.info(f'输出文件路径: {output_file}')
            vibration_data, sample_rate = self.extract_dense_vibrations(wav_file_path, min_amplitude)
            self.logger.info(f'振动数据提取完成，采样率: {sample_rate}Hz')
            self.logger.info('开始生成高保真音频')
            result = self.generate_high_fidelity_audio(vibration_data=vibration_data, kick_sound_file=kick_sound_file, output_file=output_file, output_sample_rate=sample_rate, normalize=True, volume_scale=1)
            results = [(result, output_file)]
            self.logger.info(f'高保真音频生成完成，结果: {result}')
            if create_level:
                self.logger.info('开始生成谱面')
                self.logger.info('谱面生成逻辑未实现')
            self.logger.info('音效文件生成完成')
            return results
        except Exception as e:
            self.logger.error(f'生成音频时出错: {str(e)}')
            raise Exception(f'生成音频时出错: {str(e)}')