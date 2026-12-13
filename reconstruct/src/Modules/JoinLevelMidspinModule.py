# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\JoinLevelMidspinModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import json
import logging
from Core import Parser
from Tools import get_logger
class JoinLevelMidspinModule:
    """关卡合并核心功能模块"""
    def __init__(self):
        self.files = []
        self.info = {'BPM': 0.0}
        self.logger = get_logger('JoinLevelMidspinModule', logging.INFO)
    def adofai_to_ks(self, file):
        """将Adofai关卡转换为KS时间列表"""
        self.logger.info(f'开始解析关卡文件: {file}')
        DATA = Parser(file)()
        bpm = float(DATA['settings']['bpm'])
        offset = float(DATA['settings']['offset'])
        self.logger.info(f'解析成功，BPM: {bpm}, 偏移量: {offset}')
        angleData = DATA['angleData']
        spin = (-1)
        Script = []
        t = 0
        self.logger.info(f'开始计算角度差和delay，共{len(angleData) - 1}个角度数据点')
        for i in range(len(angleData) - 1):
            if angleData[i] == 999:
                continue
            else:
                if angleData[i + 1] == 999:
                    continue
                else:
                    floor_tile = angleData[i] + 180
                    next_tile = angleData[i + 1]
                    degree = spin * (next_tile - floor_tile) % 360
                    if degree == 0:
                        degree = 360
                    delay = float(100 * degree / bpm / 3)
                    Script.append([delay, 'c'])
        self.logger.info(f'成功生成Script，共{len(Script)}个动作')
        ks = [i[0] for i in Script]
        for i in range(len(ks)):
            ks[i] = t + ks[i]
            t = ks[i]
        ks = [time + offset for time in ks]
        self.logger.info(f'成功生成KS时间列表，共{len(ks)}个时间点')
        return ks
    def make(self, files, bpm_multi, if_spin):
        """合并多个关卡文件"""
        self.logger.info(f'开始合并关卡，共{len(files)}个文件')
        if len(files) < 2:
            raise ValueError('请至少选择两个关卡文件进行合并')
        try:
            ks_total = []
            for file in files:
                self.logger.info(f'处理文件: {file}')
                ks_total += self.adofai_to_ks(file)
            ks_total.sort()
            self.logger.info(f'成功收集并排序KS时间，共{len(ks_total)}个时间点')
            data_0 = Parser(files[0])()
            bpm = float(data_0['settings']['bpm'])
            offset = float(data_0['settings']['offset'])
            song_filename = data_0['settings']['songFilename']
            vid_offset = data_0['settings']['vidOffset']
            bg_video = data_0['settings']['bgVideo']
            self.logger.info(f'从第一个文件获取基础设置，BPM: {bpm}, 偏移量: {offset}')
            bpm *= bpm_multi
            self.logger.info(f'应用BPM倍率 {bpm_multi}，最终BPM: {bpm}')
            actions = []
            decorations = []
            xdangle = []
            action_stop = [0] * len(ks_total)
            angle = 0
            last_time = ks_total[0] - 60 / bpm
            retangle = 0
            aFABOM = 0
            banana = 0
            self.logger.info(f'开始计算角度数据，共{len(ks_total)}个时间点')
            for i, t in enumerate(ks_total):
                drta_time = round(t - last_time, 5)
                if drta_time == 0:
                    xdangle += [179, 999]
                    retangle += 1
                    aFABOM += 1
                    action_stop.append(0)
                    banana += 2
                    continue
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
            if if_spin:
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
            settings = {'version': 15, 'artist': '', 'specialArtistType': 'None', 'artistPermission': '', 'song': '', 'author': 'Leaked翼龙的PTA', 'separateCountdownTime': 'true', 'previewImage': '', 'previewIcon': '', 'previewIconColor': '003f52', 'previewSongStart': 0, 'previewSongDuration': 10, 'seizureWarning': 'false', 'levelDesc': '', 'levelTags': '', 'artistLinks': 'https://space.bilibili.com/616045770', 'speedTrialAim': 0, 'difficulty': 1, 'requiredMods': [], 'songFilename': song_filename, 'bpm': bpm, 'volume': 100, 'offset': offset, 'pitch': 100, 'hitsound': 'Kick', 'hitsoundVolume': 100, 'countdownTicks': 4, 'songURL': '', 'trackColorType': 'Single', 'trackColor': 'debb7b', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'trackAnimation': 'None', 'beatsAhead': 3, 'trackDisappearAnimation': 'None', 'beatsBehind': 4, 'backgroundColor': '000000', 'showDefaultBGIfNoImage': 'true', 'showDefaultBGTile': 'true', 'defaultBGTileColor': '101121', 'defaultBGShapeType': 'Default', 'defaultBGShapeColor': 'ffffff', 'bgImage': '', 'bgImageColor': 'ffffff', 'parallax': [100, 100], 'bgDisplayMode': 'FitToScreen', 'imageSmoothing': 'true', 'lockRot': 'false', 'loopBG': 'false', 'scalingRatio': 100, 'relativeTo': 'Player', 'position': [0, 0], 'rotation': 0, 'zoom': 100, 'pulseOnFloor': 'true', 'startCamLowVFX': 'false', 'bgVideo': bg_video, 'loopVideo': 'false', 'vidOffset': vid_offset, 'floorIconOutlines': 'false', 'stickToFloors': 'true', 'planetEase': 'Linear'}
            self.logger.info('开始生成关卡JSON数据')
            source = json.dumps({'angleData': angleData, 'settings': settings, 'actions': actions, 'decorations': decorations}, indent=4, ensure_ascii=False).replace('\"true\"', 'true').replace('\"false\"', 'false')
            pathname = os.path.join(os.path.dirname(files[0]), 'Togethered_MidSpin.adofai')
            self.logger.info(f'开始保存合并后的关卡文件到: {pathname}')
            with open(pathname, 'w', encoding='utf-8') as f:
                f.write(source)
            self.logger.info(f'关卡合并完成，文件已保存，物量: {len(angleData)}')
            return (f'文件已保存 物量: {len(angleData)}', pathname)
        except Exception as e:
            raise Exception(f'生成关卡时出错: {str(e)}')
