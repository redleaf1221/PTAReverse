# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Modules\\MidiToAdofaiNewModule.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import json
import os
import math
from mido import MidiFile
import numpy as np
from Tools.Logger import get_logger
from typing import List, Dict, Tuple
class MidiToAdofaiNewModule:
    """MidiToAdofaiNew核心功能模块"""
    def __init__(self):
        self.logger = get_logger('MidiToAdofaiNew')
        self.info = {'BPM': 180, 'note_count': 0}
        self.logger.info('MidiToAdofaiNewModule初始化完成')
    def midi_to_freq(self, note):
        """将 MIDI 音符编号转换为频率Hz"""
        return 440.0 * 2.0 ** ((note - 69) / 12.0)
    def parse_midi_file(self, midi_file_path):
        # irreducible cflow, using cdg fallback
        """解析MIDI文件，获取音符信息"""
        # ***<module>.MidiToAdofaiNewModule.parse_midi_file: Failure: Different control flow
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
        all_notes = []
        for track in midi_file.tracks:
            current_tick = 0
            active_notes = {}
            for msg in track:
                current_tick += msg.time
                if msg.type == 'note_on' and msg.velocity > 0:
                    active_notes[msg.note] = {'start_tick': current_tick, 'frequency': self.midi_to_freq(msg.note)}
                    if (msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0)) and msg.note in active_notes:
                                    note_info = active_notes.pop(msg.note)
                                    note_info['end_tick'] = current_tick
                                    note_info['start_seconds'] = self.tick_to_seconds(note_info['start_tick'], time_map, ticks_per_beat)
                                    note_info['end_seconds'] = self.tick_to_seconds(note_info['end_tick'], time_map, ticks_per_beat)
                                    all_notes.append(note_info)
            for note_info in active_notes.values():
                note_info['end_tick'] = current_tick
                note_info['start_seconds'] = self.tick_to_seconds(note_info['start_tick'], time_map, ticks_per_beat)
                note_info['end_seconds'] = self.tick_to_seconds(note_info['end_tick'], time_map, ticks_per_beat)
                all_notes.append(note_info)
        self.logger.info(f'音符解析完成，共{len(all_notes)}个音符')
        return all_notes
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
                if next_index > 1:
                    prev_prev_tick, prev_prev_time = time_map[next_index - 2]
                    prev_segment_ticks = prev_tick - prev_prev_tick
                    prev_segment_seconds = prev_time - prev_prev_time
                    if prev_segment_ticks > 0:
                        tempo = prev_segment_seconds * 1000000 / (prev_segment_ticks / ticks_per_beat)
                    else:
                        tempo = 500000
                else:
                    tempo = 500000
        else:
            tempo = time_map[(-1)][1] if len(time_map) > 1 else 500000
        seconds_delta = tick_delta / ticks_per_beat * (tempo / 1000000)
        return prev_time + seconds_delta
    def generate_vibration_times(self, note_info):
        """生成音符的振动时刻列表（单位：秒）"""
        start_time = note_info['start_seconds']
        end_time = note_info['end_seconds']
        frequency = note_info['frequency']
        interval = 1.0 / frequency
        vibration_times = []
        current_time = start_time
        while current_time <= end_time:
            vibration_times.append(current_time)
            current_time += interval
        self.logger.debug(f'音符振动时间生成完成: 起始时间={start_time:.3f}s, 结束时间={end_time:.3f}s, 频率={frequency:.1f}Hz, 振动次数={len(vibration_times)}')
        return vibration_times
    def optimize_vibration_times(self, vibration_times, time_threshold=0.001):
        """优化振动列表"""
        self.logger.info(f'开始优化振动时间，原始数量: {len(vibration_times)}, 阈值: {time_threshold}s')
        vibration_times.sort()
        optimized_times = []
        prev_time = None
        for time in vibration_times:
            if prev_time is None or abs(time - prev_time) > time_threshold:
                optimized_times.append(time)
                prev_time = time
        self.logger.info(f'振动时间优化完成，优化后数量: {len(optimized_times)}')
        return optimized_times
    def make(self, midi_file_path, bpm, quality):
        """生成Adofai关卡"""
        # ***<module>.MidiToAdofaiNewModule.make: Failure: Compilation Error
        try:
            self.logger.info(f'开始生成Adofai关卡，文件: {midi_file_path}, 质量: {quality}')
            all_notes = self.parse_midi_file(midi_file_path)
            all_vibration_times = []
            self.logger.info(f'开始生成音符振动时间，共{len(all_notes)}个音符')
            for note_info in all_notes:
                vibration_times = self.generate_vibration_times(note_info)
                all_vibration_times.extend(vibration_times)
            self.logger.info(f'振动时间生成完成，共{len(all_vibration_times)}个振动点')
            quality = int(quality)
            self.logger.info(f'开始优化振动时间，质量参数: {quality}')
            all_vibration_times = self.optimize_vibration_times(all_vibration_times, 0.0102 - quality / 10000)
            ks = all_vibration_times
            self.logger.info(f'振动时间优化完成，剩余{len(ks)}个振动点')
            file_index = 1
            chunk_size = len(ks) // file_index
            chunks = [ks[i:i + chunk_size] for i in range(0, len(ks), chunk_size)]
            if len(chunks) > file_index:
                chunks[(-2)].extend(chunks[(-1)])
                chunks = chunks[:(-1)]
            index = 0
            results = []
            for ks_chunk in chunks:
                index += 1
                offset = ks_chunk[0]
                angleData = [0]
                action_Setspeed = [None] * len(ks_chunk)
                action_PositionTrack = [None] * len(ks_chunk)
                action_MoveCamera = [[]] * len(ks_chunk)
                num_tile = 0
                interval = 0
                self.logger.info(f'开始计算角度数据，共{len(ks_chunk)}个振动点')
                for i, time_ in enumerate(ks_chunk):
                    if i == 0:
                        continue
                    else:
                        if i == 1:
                            interval = ks_chunk[i] - ks_chunk[i - 1]
                            num_tile += 1
                        else:
                            if round(ks_chunk[i] - ks_chunk[i - 1], 5) == round(interval, 5):
                                num_tile += 1
                                continue
                            else:
                                self.logger.debug(f'处理第{i}个振动点，连续音符数: {num_tile}')
                                if any([num_tile == ii for ii in [0, 1, 2]]):
                                    action_Setspeed[i - num_tile] = 60 / interval
                                    action_MoveCamera[i] = [0, 0]
                                    angle_change = 0
                                else:
                                    action_Setspeed[i - num_tile] = 60 / interval * (1 - 2 / num_tile)
                                    angle_change = 360 / num_tile
                                    action_PositionTrack[i] = num_tile / math.pi / 2 + 5
                                    action_MoveCamera[i - num_tile] = [num_tile - 1, num_tile / math.pi / 2]
                                    if action_MoveCamera[i - num_tile - 1]:
                                        action_MoveCamera[i - num_tile - 1][1] += num_tile / math.pi / 2 + 5
                                for ii in range(num_tile):
                                    angleData.append(angle_change + angleData[(-1)])
                                    self.logger.debug(f'添加角度: {angleData[(-1)]:.3f}')
                                if action_PositionTrack[i - num_tile - 1]:
                                    action_PositionTrack[i - num_tile - 1] += num_tile / math.pi / 2
                                num_tile = 1
                                interval = ks_chunk[i] - ks_chunk[i - 1]
                self.logger.info(f'角度数据计算完成，共{len(angleData)}个角度值')
                self.logger.info('开始生成动作列表')
                actions = []
                decorations = []
                speed_count = 0
                for j, k in enumerate(action_Setspeed):
                    if k:
                        actions.append({'floor': j, 'eventType': 'SetSpeed', 'speedType': 'Bpm', 'beatsPerMinute': k, 'bpmMultiplier': 1, 'angleOffset': 0})
                        speed_count += 1
                self.logger.info(f'添加了{speed_count}个速度变化动作')
                position_count = 0
                for j, k in enumerate(action_PositionTrack):
                    if k:
                        actions.append({'floor': j, 'eventType': 'PositionTrack', 'positionOffset': [k, 0], 'relativeTo': [0, 'ThisTile'], 'justThisTile': 'false', 'editorOnly': 'false'})
                        position_count += 1
                self.logger.info(f'添加了{position_count}个位移动作')
                camera_count = 0
                for j, k in enumerate(action_MoveCamera):
                    if k:
                        actions.append({'floor': j, 'eventType': 'MoveCamera', 'relativeTo': 'Tile', 'duration': k[0], 'position': [k[1], 'null'], 'angleOffset': 0, 'ease': 'Linear', 'dontDisable': 'false', 'minVfxOnly': 'false', 'eventTag': ''})
                        camera_count += 1
                self.logger.info(f'添加了{camera_count}个摄像头位移动作')
                settings = {'version': 15, 'artist': '', 'specialArtistType': 'None', 'artistPermission': '', 'song': '', 'author': 'Leaked翼龙的PTA', 'separateCountdownTime': 'true', 'previewImage': '', 'previewIcon': '', 'previewIconColor': '003f52', 'previewSongStart': 0, 'previewSongDuration': 10, 'seizureWarning': 'false', 'levelDesc': '', 'levelTags': '', 'artistLinks': 'https://space.bilibili.com/616045770', 'speedTrialAim': 0, 'difficulty': 1, 'requiredMods': [], 'songFilename': '', 'bpm': initial_bpm, 'volume': 100, 'offset': offset if index == 1 else 1000, 'pitch': 100, 'hitsound': 'Kick', 'hitsoundVolume': 100, 'countdownTicks': 4, 'trackColorType': 'Single', 'trackColor': 'debb7b', 'secondaryTrackColor': 'ffffff', 'trackColorAnimDuration': 2, 'trackColorPulse': 'None', 'trackPulseLength': 10, 'trackStyle': 'Standard', 'trackTexture': '', 'trackTextureScale': 1, 'trackGlowIntensity': 100, 'trackAnimation': 'None', 'beatsAhead': 3, 'trackDisappearAnimation': 'None', 'beatsBehind': 4, 'backgroundColor': '000000', 'showDefaultBGIfNoImage': 'true', 'showDefaultBGTile': 'true', 'defaultBGTileColor': '101121', 'defaultBGShapeType': 'Default', 'defaultBGShapeColor': 'ffffff', 'bgImage': '', 'bgImageColor': 'ffffff', 'parallax': [100, 100], 'bgDisplayMode': 'FitToScreen', 'imageSmoothing': 'true', 'lockRot': 'false', 'loopBG': 'false', 'scalingRatio': 100, 'relativeTo': 'Player', 'position': [0, 0], 'rotation': 0, 'zoom': 100, 'pulseOnFloor': 'true', 'startCamLowVFX': 'false', 'bgVideo': '', 'loopVideo': 'false', 'vidOffset': 0, 'floorIconOutlines': 'false', 'stickToFloors': 'true', 'planetEase': 'Linear', 'planetEaseParts': 1}
                self.logger.info('开始生成关卡JSON数据')
                source = json.dumps({'angleData': angleData, 'settings': settings, 'actions': actions, 'decorations': decorations}, indent=4, ensure_ascii=False).replace('\"true\"', 'true').replace('\"false\"', 'false').replace('\"null\"', 'null')
                filename = f'MidiToAdofaiQuan_{os.path.splitext(os.path.basename(midi_file_path))[0]}.adofai'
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
