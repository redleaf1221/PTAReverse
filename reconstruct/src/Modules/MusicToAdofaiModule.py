# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\MusicToAdofaiModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import librosa
import json
import os
import logging
from Tools import get_logger
class MusicToAdofaiModule:
    """音乐转关卡核心功能模块"""
    def __init__(self):
        self.info = {'BPM': 10000}
        self.logger = get_logger('MusicToAdofaiModule', logging.INFO)
    def get_peak_times(self, audio_file, xcc):
        """获取音频文件的峰值时间点"""
        self.logger.info(f'开始分析音频文件: {audio_file}')
        y, sr = librosa.load(audio_file)
        self.logger.info(f'音频加载成功，采样率: {sr}')
        peaks = librosa.util.peak_pick(y, pre_max=1, post_max=1, pre_avg=1, post_avg=1, delta=xcc, wait=5)
        self.logger.info(f'成功检测到{len(peaks)}个峰值')
        peak_times = [i / sr * 1000 for i in peaks]
        return peak_times
    def get_points(self, file, xcc):
        """获取音频的时间点"""
        self.logger.info(f'开始获取音频时间点，精度: {xcc}')
        audio_file_path = file
        peak_times = self.get_peak_times(audio_file_path, xcc)
        self.logger.info(f'成功获取{len(peak_times)}个时间点')
        return peak_times
    def generate_bpm_list(self, vibration_times, initial_bpm=5000):
        """生成BPM列表"""
        self.logger.info(f'开始生成BPM列表，初始BPM: {initial_bpm}')
        bpm_list = [None] * len(vibration_times)
        current_bpm = initial_bpm
        bpm_list[0] = current_bpm
        for i in range(1, len(vibration_times)):
            interval = vibration_times[i] - vibration_times[i - 1]
            angle_change = interval * current_bpm * 3
            while angle_change < 90:
                angle_change = interval * current_bpm * 3
                current_bpm *= 1.1
            bpm_list[i] = current_bpm
        self.logger.info(f'BPM列表生成完成，共{len(bpm_list)}个BPM值')
        return bpm_list
    def make(self, audio_file, initial_bpm, accuracy, if_rotate, normalize_bpm, wavemap):
        """将音频转换为Adofai关卡"""
        self.logger.info(f'开始将音频转换为Adofai关卡，文件: {audio_file}')
        try:
            peak_times = self.get_points(audio_file, accuracy)
            vibration_times = [time / 1000 for time in peak_times]
            if not vibration_times:
                raise ValueError('未检测到音频峰值，请调整精度参数')
            self.logger.info('开始计算BPM列表')
            bpm_list = self.generate_bpm_list(vibration_times, initial_bpm)
            bpm = initial_bpm
            if normalize_bpm:
                avg_bpm = sum(bpm_list) / len(bpm_list)
                bpm = avg_bpm
                self.logger.info(f'应用BPM标准化，平均BPM: {bpm}')
            self.logger.info('开始生成关卡数据')
            actions = []
            decorations = []
            xdangle = []
            action_stop = [0] * len(vibration_times)
            angle = 0
            last_time = vibration_times[0] - 60 / bpm
            retangle = 0
            aFABOM = 0
            banana = 0
            self.logger.info(f'开始计算角度数据，共{len(vibration_times)}个时间点')
            for i, t in enumerate(vibration_times):
                drta_time = round(t - last_time, 5)
                if drta_time == 0:
                    xdangle += [179, 999]
                    retangle += 1
                    aFABOM += 1
                    action_stop.append(0)
                    banana += 2
                else:
                    if banana:
                        actions.append({'floor': i - banana + aFABOM, 'eventType': 'ColorTrack', 'trackColorType': 'Single', 'trackColor': 'dd7a7aff', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'justThisTile': 'true'})
                        decorations.append({'floor': i - banana + aFABOM, 'eventType': 'AddText', 'decText': str(int(banana / 2 + 1)), 'font': 'Default', 'position': [0, 0], 'relativeTo': 'Tile', 'pivotOffset': [0, 0], 'rotation': 0, 'lockRotation': 'false', 'scale': [100, 100], 'lockScale': 'false', 'color': 'ffffff', 'opacity': 100, 'depth': -1, 'parallax': [0, 0], 'parallaxOffset': [0, 0], 'tag': str(i - banana + aFABOM)})
                        actions.append({'floor': i - banana + aFABOM, 'eventType': 'MoveDecorations', 'duration': 2, 'tag': str(i - banana + aFABOM), 'opacity': 0, 'angleOffset': 0, 'ease': 'Linear', 'eventTag': ''})
                        banana = 0
                    a = drta_time * bpm * 3
                    self.logger.debug(f'计算第{i}个音符角度: 时间差={drta_time}s, BPM={bpm}, 初始角度={a}')
                    while abs(a) >= 360:
                        action_stop[i + aFABOM] += 1
                        if a > 0:
                            a -= 180
                        else:
                            a += 180
                    angle = 180 - a + retangle
                    self.logger.debug(f'第{i}个音符最终角度: {angle}')
                    retangle = 0
                    xdangle.append(angle)
                    last_time = t
            self.logger.info(f'角度数据计算完成，共{len(xdangle)}个角度值')
            remain_angle = 0
            action_spin = [False] * len(xdangle)
            if if_rotate:
                self.logger.info('开始计算旋转动作')
                spin = False
                for i, angle in enumerate(xdangle):
                    if i + 1 < len(xdangle):
                        if angle != 0 and angle != 999 and xdangle[i + 1] != 999:
                            remain_angle += angle
                            if remain_angle > 90:
                                action_spin[i] = True
                                self.logger.debug(f'在第{i}个音符处添加旋转动作')
                                spin = not spin
                                remain_angle = 0
                    if spin and angle != 999:
                        xdangle[i] = -xdangle[i]
            self.logger.info(f'旋转动作计算完成，共{sum(action_spin)}个旋转点')
            self.logger.info('开始生成angleData')
            angleData = []
            angle = 0
            for i, k in enumerate(xdangle):
                if k == 999:
                    angleData.append(k)
                    angle -= 180
                else:
                    angle += k
                    angleData.append(round(angle, 3))
                    if angle > 180:
                        angle -= 360
                    else:
                        if angle < -180:
                            angle += 360
            self.logger.info(f'angleData生成完成，共{len(angleData)}个角度数据点')
            self.logger.info('开始优化angleData')
            for i, k in enumerate(angleData):
                if i == 0:
                    continue
                else:
                    if (angleData[i] - angleData[i - 1]) % 360 == 180 and angleData[i] - angleData[i - 1] < 0 and action_stop[i]:
                        action_stop[i] += 1
                        self.logger.debug(f'优化第{i}个角度数据，增加停顿次数')
            self.logger.info('开始生成动作列表')
            for i, k in enumerate(action_stop):
                if k > 0:
                    if k > 1:
                        actions.append({'floor': i, 'eventType': 'Pause', 'duration': k, 'countdownTicks': k, 'angleCorrectionDir': -1})
                    else:
                        actions.append({'floor': i, 'eventType': 'Pause', 'duration': k, 'countdownTicks': 0, 'angleCorrectionDir': -1})
                    actions.append({'floor': i, 'eventType': 'ColorTrack', 'trackColorType': 'Single', 'trackColor': 'c7c7c7ff', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'justThisTile': 'true'})
                    decorations.append({'floor': i, 'eventType': 'AddText', 'decText': str(k), 'font': 'Default', 'position': [0, 0], 'relativeTo': 'Tile', 'pivotOffset': [0, 0], 'rotation': 0, 'lockRotation': 'false', 'scale': [100, 100], 'lockScale': 'false', 'color': 'ffffff', 'opacity': 100, 'depth': -1, 'parallax': [0, 0], 'parallaxOffset': [0, 0], 'tag': str(i)})
                    actions.append({'floor': i, 'eventType': 'MoveDecorations', 'duration': 2, 'tag': str(i), 'opacity': 0, 'angleOffset': 0, 'ease': 'Linear', 'eventTag': ''})
                    self.logger.debug(f'在第{i}个音符处添加停顿动作，持续{int(k)}拍')
            for i, k in enumerate(action_spin):
                if k:
                    actions.append({'floor': i, 'eventType': 'Twirl'})
                    self.logger.debug(f'在第{i}个音符处添加旋转动作')
            self.logger.info(f'动作列表生成完成，共{len(actions)}个动作')
            self.logger.info('开始生成关卡设置')
            settings = {'version': 15, 'artist': '', 'specialArtistType': 'None', 'artistPermission': '', 'song': '', 'author': 'Leaked翼龙的PTA', 'separateCountdownTime': 'true', 'previewImage': '', 'previewIcon': '', 'previewIconColor': '003f52', 'previewSongStart': 0, 'previewSongDuration': 10, 'seizureWarning': 'false', 'levelDesc': '', 'levelTags': '', 'artistLinks': 'https://space.bilibili.com/616045770', 'speedTrialAim': 0, 'difficulty': 1, 'requiredMods': [], 'songFilename': os.path.basename(audio_file), 'bpm': bpm, 'volume': 100, 'offset': vibration_times[0], 'pitch': 100, 'hitsound': 'Kick', 'hitsoundVolume': 100, 'countdownTicks': 4, 'trackColorType': 'Single', 'trackColor': 'debb7b', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'trackAnimation': 'None', 'beatsAhead': 3, 'trackDisappearAnimation': 'Fade', 'beatsBehind': 0, 'backgroundColor': '000000', 'showDefaultBGIfNoImage': 'true', 'showDefaultBGTile': 'true', 'defaultBGTileColor': '101121', 'defaultBGShapeType': 'Default', 'defaultBGShapeColor': 'ffffff', 'bgImage': '', 'bgImageColor': 'ffffff', 'parallax': [100, 100], 'bgDisplayMode': 'FitToScreen', 'imageSmoothing': 'true', 'lockRot': 'false', 'loopBG': 'false', 'scalingRatio': 100, 'relativeTo': 'Player', 'position': [0, 0], 'rotation': 0, 'zoom': 100, 'pulseOnFloor': 'true', 'startCamLowVFX': 'false', 'bgVideo': '', 'loopVideo': 'false', 'vidOffset': 0, 'floorIconOutlines': 'false', 'stickToFloors': 'true', 'planetEase': 'Linear', 'planetEaseParts': 1, 'planetEasePartBehavior': 'Mirror', 'customClass': '', 'defaultTextColor': 'ffffff', 'defaultTextShadowColor': '00000050', 'congratsText': '', 'perfectText': '', 'legacyFlash': 'false', 'legacyCamRelativeTo': 'false', 'legacySpriteTiles': 'false', 'legacyTween': 'false', 'disableV15Features': 'false'}
            self.logger.info('开始生成关卡JSON数据')
            level_data = {'angleData': angleData, 'settings': settings, 'actions': actions, 'decorations': decorations}
            source = json.dumps(level_data, indent=4, ensure_ascii=False)
            source = source.replace('\"true\"', 'true').replace('\"false\"', 'false')
            filename = os.path.splitext(os.path.basename(audio_file))[0] + '_MusicToAdofai.adofai'
            pathname = os.path.join(os.path.dirname(audio_file), filename)
            self.logger.info(f'开始保存关卡文件到: {pathname}')
            with open(pathname, 'w', encoding='utf-8') as f:
                f.write(source)
            self.logger.info(f'关卡文件保存成功，物量: {len(angleData)}')
            return (f'文件已保存 物量: {len(angleData)}', pathname)
        except Exception as e:
            self.logger.error(f'生成关卡时出错: {str(e)}')
            raise Exception(f'生成关卡时出错: {str(e)}')
