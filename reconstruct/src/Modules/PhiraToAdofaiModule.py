# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\PhiraToAdofaiModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import json
import os
from typing import List
import logging
from Core import Parser, Scripter
from Tools import get_logger
class PhiraToAdofaiModule:
    """PhiraToAdofai核心功能模块"""
    def __init__(self):
        self.ks = []
        self.info = {'BPM': 0, '关卡名称': ''}
        self.logger = get_logger('PhiraToAdofaiModule', logging.INFO)
    def parse_phira_notes(self, file_path: str) -> List[float]:
        """\n        严格遵循 RPE 格式规范的时间戳解析\n        支持动态 BPM 和节拍计算\n        增加严谨的异常捕捉与错误提示\n        """
        self.logger.info(f'开始解析Phira关卡文件: {file_path}')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                chart = json.load(f)
            self.logger.info('成功读取关卡文件，开始解析META信息')
        except FileNotFoundError:
            raise FileNotFoundError(f'未找到指定的关卡文件: {file_path}')
        except json.JSONDecodeError:
            raise json.JSONDecodeError(f'关卡文件不是有效的JSON格式: {file_path}', doc=str(file_path), pos=0)
        except Exception as e:
            raise Exception(f'读取关卡文件时出错: {str(e)}')
        try:
            meta = chart['META']
            offset = meta['offset'] / 1000
            self.logger.info(f'成功解析META信息，偏移量: {offset}秒')
        except KeyError as e:
            raise KeyError(f'关卡META信息缺失: {str(e)}')
        except Exception as e:
            raise Exception(f'解析META时出错: {str(e)}')
        try:
            bpm_list = sorted(chart['BPMList'], key=lambda x: self._parse_beat(x['startTime']))
            self.logger.info(f'成功解析BPMList，共{len(bpm_list)}个BPM变化点')
        except KeyError as e:
            raise KeyError(f'BPMList信息缺失: {str(e)}')
        except Exception as e:
            raise Exception(f'解析BPMList时出错: {str(e)}')
        bpm_timeline = []
        try:
            if bpm_list:
                first_bpm = bpm_list[0]
                initial_beat = self._parse_beat(first_bpm['startTime'])
                bpm_timeline.append({'start_beat': initial_beat, 'bpm': first_bpm['bpm'], 'start_time': initial_beat * (60 / first_bpm['bpm'])})
                self.logger.info(f"BPM时间线初始化，初始BPM: {first_bpm['bpm']}")
                for i in range(1, len(bpm_list)):
                    current = bpm_list[i]
                    prev = bpm_timeline[i - 1]
                    beat_diff = self._parse_beat(current['startTime']) - prev['start_beat']
                    time_diff = beat_diff * (60 / prev['bpm'])
                    bpm_timeline.append({'start_beat': self._parse_beat(current['startTime']), 'bpm': current['bpm'], 'start_time': prev['start_time'] + time_diff})
                self.logger.info(f'BPM时间线构建完成，共{len(bpm_timeline)}个时间段')
        except Exception as e:
            raise Exception(f'构建BPM时间线时出错: {str(e)}')
        def beat_to_seconds(beat_array: List[int]) -> float:
            try:
                measure, numerator, denominator = beat_array
                total_beat = measure + numerator / denominator
                if not bpm_timeline:
                    return total_beat * 0.5 + offset
                else:
                    time = 0.0
                    current_bpm = bpm_timeline[0]['bpm']
                    last_segment = bpm_timeline[0]
                    for segment in bpm_timeline[1:]:
                        if total_beat < segment['start_beat']:
                            beat_diff = total_beat - last_segment['start_beat']
                            time = last_segment['start_time'] + beat_diff * (60 / current_bpm)
                            break
                        else:
                            current_bpm = segment['bpm']
                            last_segment = segment
                    else:
                        beat_diff = total_beat - last_segment['start_beat']
                        time = last_segment['start_time'] + beat_diff * (60 / current_bpm)
                    return time + offset
            except Exception as e:
                raise Exception(f'节拍转时间时出错: {str(e)}')
        timestamps = []
        try:
            judge_lines = chart.get('judgeLineList', [])
            self.logger.info(f'开始解析音符，共{len(judge_lines)}个判定线')
            for judge_line in judge_lines:
                notes = judge_line.get('notes', [])
                for note in notes:
                    if 'startTime' in note:
                        timestamps.append(beat_to_seconds(note['startTime']))
            self.logger.info(f'音符解析完成，共{len(timestamps)}个音符')
        except Exception as e:
            raise Exception(f'解析音符时间时出错: {str(e)}')
        sorted_timestamps = sorted(timestamps)
        self.logger.info(f'时间戳排序完成，返回{len(sorted_timestamps)}个时间点')
        return sorted_timestamps
    def _parse_beat(self, beat_array: List[int]) -> float:
        """将 [measure, numerator, denominator] 转换为总拍数(浮点)"""
        measure, numerator, denominator = beat_array
        return measure * 4 + numerator / denominator
    def adofai_to_ks(self, file):
        """将Adofai关卡转换为KS时间列表"""
        DATA = Parser(file)()
        scripter = Scripter(DATA)
        t = 0
        ks = [i[0] for i in scripter.get_ks()[0]]
        for i in range(len(ks)):
            ks[i] = t + ks[i]
            t = ks[i]
        return ks
    def make(self, file, bpm_multi, if_spin):
        # irreducible cflow, using cdg fallback
        """生成Adofai关卡"""
        # ***<module>.PhiraToAdofaiModule.make: Failure: Compilation Error
        self.logger.info(f'开始生成Adofai关卡，文件: {file}')
        try:
            with open(file, 'r', encoding='utf-8') as f:
                level_data = json.load(f)
            self.logger.info('成功读取关卡文件，开始解析关卡信息')
            if level_data.get('BPMList') and (not level_data['BPMList'][0].get('bpm')):
                raise ValueError('BPM信息缺失')
            else:
                if not level_data.get('META') or not level_data['META'].get('name'):
                    raise ValueError('关卡名称缺失')
                else:
                    self.info['BPM'] = level_data['BPMList'][0]['bpm']
                    self.info['关卡名称'] = level_data['META']['name']
                    self.logger.info(f"成功解析关卡信息，BPM: {self.info['BPM']}, 关卡名称: {self.info['关卡名称']}")
        except FileNotFoundError:
            raise FileNotFoundError('未找到指定的关卡文件')
        except json.JSONDecodeError:
            raise json.JSONDecodeError('关卡文件不是有效的JSON格式', doc=str(file), pos=0)
        except Exception as e:
            raise Exception(f'读取关卡信息时出错: {str(e)}')
        bpm = float(self.info['BPM'])
        bpm *= bpm_multi
        self.logger.info(f'应用BPM倍率 {bpm_multi}，最终BPM: {bpm}')
        ks = self.parse_phira_notes(file)
        self.logger.info(f'成功解析Phira音符，共{len(ks)}个音符')
        actions = []
        decorations = []
        xdangle = []
        action_stop = [0] * len(ks)
        angle = 0
        last_time = ks[0] - 60 / bpm
        retangle = 0
        aFABOM = 0
        banana = 0
        self.logger.info(f'开始计算角度数据，共{len(ks)}个时间点')
        for i, t in enumerate(ks):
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
                    decorations.append({'floor': i - banana + aFABOM, 'eventType': 'AddText', 'decText': str(int(banana / 2 + 1)), 'font': 'Default', 'position': [0, 0], 'relativeTo': 'Tile', 'pivotOffset': [0, 0], 'rotation': 0, 'lockRotation': 'false', 'scale': [100, 100], 'lockScale': 'false', 'color': 'ffffff', 'opacity': 100, 'depth': (-1), 'parallax': [0, 0], 'parallaxOffset': [0, 0], 'tag': str(i - banana + aFABOM)})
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
        settings = {'version': 15, 'artist': '', 'specialArtistType': 'None', 'artistPermission': '', 'song': '', 'author': 'Leaked翼龙的PTA', 'separateCountdownTime': 'true', 'previewImage': '', 'previewIcon': '', 'previewIconColor': '003f52', 'previewSongStart': 0, 'previewSongDuration': 10, 'seizureWarning': 'false', 'levelDesc': '', 'levelTags': '', 'artistLinks': 'https://space.bilibili.com/616045770', 'speedTrialAim': 0, 'difficulty': 1, 'requiredMods': [], 'songFilename': '', 'bpm': bpm, 'volume': 100, 'offset': ks[0], 'pitch': 100, 'hitsound': 'Kick', 'hitsoundVolume': 100, 'countdownTicks': 4, 'trackColorType': 'Single', 'trackColor': 'debb7b', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'trackAnimation': 'None', 'beatsAhead': 3, 'trackDisappearAnimation': 'None', 'beatsBehind': 4, 'backgroundColor': '000000', 'showDefaultBGIfNoImage': 'true', 'showDefaultBGTile': 'true', 'defaultBGTileColor': '101121', 'defaultBGShapeType': 'Default', 'defaultBGShapeColor': 'ffffff', 'bgImage': '', 'bgImageColor': 'ffffff', 'parallax': [100, 100], 'bgDisplayMode': 'FitToScreen', 'imageSmoothing': 'true', 'lockRot': 'false', 'loopBG': 'false', 'scalingRatio': 100, 'relativeTo': 'Player', 'position': [0, 0], 'rotation': 0, 'zoom': 100, 'pulseOnFloor': 'true', 'startCamLowVFX': 'false', 'bgVideo': '', 'loopVideo': 'false', 'vidOffset': 0, 'floorIconOutlines': 'false', 'stickToFloors': 'true', 'planetEase': 'Linear', 'planetEaseParts': 1}
        self.logger.info('开始生成关卡JSON数据')
        source = json.dumps({'angleData': angleData, 'settings': settings, 'actions': actions, 'decorations': decorations}, indent=4, ensure_ascii=False).replace('\"true\"', 'true').replace('\"false\"', 'false')
        filename = os.path.splitext(os.path.basename(file))[0] + '_Remade.adofai'
        pathname = os.path.join(os.path.dirname(file), filename)
        self.logger.info(f'开始保存关卡文件到: {pathname}')
        with open(pathname, 'w', encoding='utf-8') as f:
            f.write(source)
        self.logger.info(f'关卡文件保存成功，物量: {len(angleData)}')
        return (f'文件已保存 物量: {len(angleData)}', pathname)
