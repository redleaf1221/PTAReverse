# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Core\\AudioGenerator.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import numpy as np
import soundfile as sf
class AudioGenerator:
    """音频生成器类"""
    def VibrationToWav(self, vibration_times, kick_sound_file='hit.wav', output_file='output.wav', sample_rate=44100):
        """\n        高性能版音频生成工具（直接操作 NumPy 数组）\n        :param vibration_times: 振动时刻列表（单位：秒）\n        :param kick_sound_file: 底鼓音频文件路径\n        :param output_file: 输出文件名\n        :param sample_rate: 采样率（需与底鼓音频一致）\n        """
        kick_data, kick_rate = sf.read(kick_sound_file)
        if kick_data.ndim > 1:
            kick_data = kick_data.mean(axis=1)
        kick_samples = len(kick_data)
        max_time = np.max(vibration_times)
        total_samples = int(max_time * sample_rate) + kick_samples
        audio_buffer = np.zeros(total_samples, dtype=np.float32)
        positions = (np.array(vibration_times) * sample_rate).astype(int)
        for pos in positions:
            end = pos + kick_samples
            if end > total_samples:
                kick_part = kick_data[:total_samples - pos]
            else:
                kick_part = kick_data
            audio_buffer[pos:pos + len(kick_part)] += kick_part
        peak = np.max(np.abs(audio_buffer))
        if peak > 1.0:
            audio_buffer /= peak * 1.05
        sf.write(output_file, audio_buffer, sample_rate)
        return f'音频已保存为 {output_file}({len(vibration_times)}次振动,音频时长约 {len(audio_buffer) / sample_rate:.2f}秒)'