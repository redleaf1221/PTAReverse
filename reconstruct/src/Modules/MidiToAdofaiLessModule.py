# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\MidiToAdofaiLessModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import json
import os
import logging
from mido import MidiFile
from typing import List, Dict, Tuple
from Tools import get_logger
class MidiToAdofaiLessModule:
    """MidiToAdofaiLess核心功能模块"""
    def __init__(self):
        self.info = {'BPM': 180, 'note_count': 0}
        self.logger = get_logger('MidiToAdofaiLessModule', logging.INFO)
    def get_midi_info(self, midi_file_path):
        """获取MIDI文件信息"""
        self.logger.info(f'开始分析MIDI文件: {midi_file_path}')
        try:
            midi_file = MidiFile(midi_file_path)
            bpm = 120.0
            note_count = 0
            for track in midi_file.tracks:
                for msg in track:
                    if msg.type == 'set_tempo' and bpm == 120.0:
                            bpm = round(60000000 / msg.tempo, 2)
                    if msg.type == 'note_on' and msg.velocity > 0:
                            note_count += 1
            self.info['BPM'] = bpm
            self.info['note_count'] = note_count
            self.logger.info(f'MIDI文件分析完成，BPM: {bpm}, 音符数: {note_count}')
            return (bpm, note_count)
        except Exception as e:
            self.logger.error(f'获取MIDI信息失败: {str(e)}')
            raise Exception(f'获取MIDI信息失败: {str(e)}')
    def midi_to_freq(self, note):
        """将 MIDI 音符编号转换为频率Hz"""
        return 440.0 * 2.0 ** ((note - 69) / 12.0)
    def parse_midi_file(self, midi_file_path):
        """解析MIDI文件，获取音符开始时间"""
        self.logger.info(f'开始解析MIDI文件: {midi_file_path}')
        midi_file = MidiFile(midi_file_path)
        ticks_per_beat = midi_file.ticks_per_beat
        self.logger.info(f'MIDI文件加载成功，每拍 ticks: {ticks_per_beat}')
        tempo_map = {}
        for track in midi_file.tracks:
            current_tick = 0
            for msg in track:
                current_tick += msg.time
                if msg.type == 'set_tempo':
                    tempo_map[current_tick] = msg.tempo
        if not tempo_map:
            tempo_map = {0: 500000}
            self.logger.info('未找到BPM事件，使用默认BPM: 120')
        tempo_list = sorted(tempo_map.items(), key=lambda x: x[0])
        self.logger.info(f'成功收集{len(tempo_list)}个BPM变化事件')
        time_map = []
        current_time = 0.0
        last_tick = 0
        last_tempo = tempo_list[0][1] if tempo_list else 500000
        time_map.append((0, 0.0))
        self.logger.info('开始构建时间映射表')
        for tick, tempo in tempo_list:
            if tick <= last_tick:
                continue
            else:
                tick_delta = tick - last_tick
                seconds_delta = tick_delta / ticks_per_beat * (last_tempo / 1000000)
                current_time += seconds_delta
                time_map.append((tick, current_time))
                last_tick = tick
                last_tempo = tempo
        all_note_times = []
        self.logger.info('开始解析音符')
        for track in midi_file.tracks:
            current_tick = 0
            for msg in track:
                current_tick += msg.time
                if msg.type == 'note_on' and msg.velocity > 0:
                        start_seconds = self.tick_to_seconds(current_tick, time_map, ticks_per_beat)
                        all_note_times.append(start_seconds)
        sorted_note_times = sorted(all_note_times)
        self.logger.info(f'音符解析完成，共{len(sorted_note_times)}个音符')
        return sorted_note_times
    def tick_to_seconds(self, tick, time_map, ticks_per_beat):
        """使用BPM时间线将tick转换为秒"""
        prev_tick, prev_time = time_map[0]
        for map_tick, map_time in time_map:
            if map_tick > tick:
                break
            else:
                prev_tick = map_tick
                prev_time = map_time
        tick_delta = tick - prev_tick
        next_index = time_map.index((prev_tick, prev_time)) + 1
        if next_index < len(time_map):
            next_tick, next_time = time_map[next_index]
            segment_ticks = next_tick - prev_tick
            segment_seconds = next_time - prev_time
            if segment_ticks > 0:
                tempo = segment_seconds * 1000000 / (segment_ticks / ticks_per_beat)
            else:
                tempo = 500000
        else:
            tempo = 500000
        seconds_delta = tick_delta / ticks_per_beat * (tempo / 1000000)
        return prev_time + seconds_delta
    def make(self, midi_file_path, bpm, if_spin, if_dedup):
        """生成Adofai关卡"""
        # ***<module>.MidiToAdofaiLessModule.make: Failure: Compilation Error
        self.logger.info(f'开始生成Adofai关卡，文件: {midi_file_path}')
        try:
            note_times = self.parse_midi_file(midi_file_path)
            if not note_times:
                raise ValueError('未找到有效的音符')
            else:
                self.logger.info(f'开始处理音符时间，共{len(note_times)}个音符')
                if if_dedup:
                    note_times.sort()
                    unique_times = []
                    prev_time = None
                    for time in note_times:
                        if prev_time is None or time - prev_time > 0.001:
                            unique_times.append(time)
                            prev_time = time
                    ks = unique_times
                    self.logger.info(f'去重后剩余{len(ks)}个音符')
                else:
                    ks = sorted(note_times)
                action_Setspeed = [bpm] + [None] * (len(ks) - 1)
                temp = [[i, j] for i, j in zip(ks, action_Setspeed)]
                file_index = 1
                chunk_size = len(temp) // file_index
                chunks = [temp[i:i + chunk_size] for i in range(0, len(temp), chunk_size)]
                if len(chunks) > file_index:
                    chunks[(-2)].extend(chunks[(-1)])
                    chunks = chunks[:(-1)]
                index = 0
                results = []
                for chunk in chunks:
                    ks_chunk, action_Setspeed = zip(*chunk)
                    ks_chunk, action_Setspeed = (list(ks_chunk), list(action_Setspeed))
                    action_Setspeed[0] = bpm
                    index += 1
                    offset = ks_chunk[0]
                    self.logger.info(f'处理第{index}个关卡块，共{len(ks_chunk)}个音符')
                    actions = []
                    decorations = []
                    xdangle = []
                    action_stop = [0] * len(ks_chunk)
                    angle = 0
                    last_time = ks_chunk[0] - 60 / bpm
                    current_bpm = action_Setspeed[0]
                    retangle = 0
                    aFABOM = 0
                    banana = 0
                    self.logger.info('开始计算角度数据')
                    for i, time in enumerate(ks_chunk):
                        current_bpm = action_Setspeed[i] if action_Setspeed[i] else current_bpm
                        drta_time = round(time - last_time, 3)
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
                            a = drta_time * current_bpm * 3
                            self.logger.debug(f'计算第{i}个音符角度: 时间差={drta_time}s, BPM={current_bpm}, 初始角度={a}')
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
                            last_time = time
                    self.logger.info(f'角度计算完成，共{len(xdangle)}个角度值')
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
                    settings = {'version': 15, 'artist': '', 'specialArtistType': 'None', 'artistPermission': '', 'song': '', 'author': 'Leaked翼龙的PTA', 'separateCountdownTime': 'true', 'previewImage': '', 'previewIcon': '', 'previewIconColor': '003f52', 'previewSongStart': 0, 'previewSongDuration': 10, 'seizureWarning': 'false', 'levelDesc': '', 'levelTags': '', 'artistLinks': 'https://space.bilibili.com/616045770', 'speedTrialAim': 0, 'difficulty': 1, 'requiredMods': [], 'songFilename': '', 'bpm': initial_bpm, 'volume': 100, 'offset': ks_chunk[0] if index == 1 else 1000, 'pitch': 100, 'hitsound': 'Kick', 'hitsoundVolume': 100, 'countdownTicks': 4, 'trackColorType': 'Single', 'trackColor': 'debb7b', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'trackAnimation': 'None', 'beatsAhead': 3, 'trackDisappearAnimation': 'None', 'beatsBehind': 4, 'backgroundColor': '000000', 'showDefaultBGIfNoImage': 'true', 'showDefaultBGTile': 'true', 'defaultBGTileColor': '101121', 'defaultBGShapeType': 'Default', 'defaultBGShapeColor': 'ffffff', 'bgImage': '', 'bgImageColor': 'ffffff', 'parallax': [100, 100], 'bgDisplayMode': 'FitToScreen', 'imageSmoothing': 'true', 'lockRot': 'false', 'loopBG': 'false', 'scalingRatio': 100, 'relativeTo': 'Player', 'position': [0, 0], 'rotation': 0, 'zoom': 100, 'pulseOnFloor': 'true', 'startCamLowVFX': 'false', 'bgVideo': '', 'loopVideo': 'false', 'vidOffset': 0, 'floorIconOutlines': 'false', 'stickToFloors': 'true', 'planetEase': 'Linear', 'planetEaseParts': 1}
                    self.logger.info('开始生成关卡JSON数据')
                    source = json.dumps({'angleData': angleData, 'settings': settings, 'actions': actions, 'decorations': decorations}, indent=4, ensure_ascii=False).replace('\"true\"', 'true').replace('\"false\"', 'false')
                    if file_index == 1:
                        filename = f'MidiToAdofaiLess_{os.path.splitext(os.path.basename(midi_file_path))[0]}.adofai'
                    else:
                        filename = f'MidiToAdofaiLess_{os.path.splitext(os.path.basename(midi_file_path))[0]}_{index}.adofai'
                    pathname = os.path.join(os.path.dirname(midi_file_path), filename)
                    self.logger.info(f'开始保存关卡文件到: {pathname}')
                    with open(pathname, 'w', encoding='utf-8') as f:
                        f.write(source)
                    results.append((f'文件已保存 物量: {len(angleData)}', pathname))
                    self.logger.info(f'关卡文件保存成功，物量: {len(angleData)}')
                return results
        except Exception as e:
            self.logger.error(f'生成关卡时出错: {str(e)}')
            raise Exception(f'生成关卡时出错: {str(e)}')
