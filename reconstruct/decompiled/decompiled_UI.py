# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'UI.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import ttkbootstrap as tb
import tkinter as tk
from tkinter import messagebox, filedialog
from typing import Optional, Tuple, List
import logging
import os
import json
from Tools import get_logger, Verify
from Modules import *
from Core import AudioGenerator
logger = get_logger('UI', logging.INFO)
class BaseTab(tb.Frame):
    """标签页基类"""
    def __init__(self, master, title):
        super().__init__(master)
        self.master = master
        self.title = title
        self.create_widgets()
    def create_widgets(self):
        """创建标签页组件"""
        return
    def execute(self):
        """执行功能"""
        return
class PhiraToAdofaiTab(BaseTab):
    """PhiraToAdofai标签页"""
    def __init__(self, master):
        self.module = PhiraToAdofaiModule()
        super().__init__(master, 'PhiraToAdofai')
    def create_widgets(self):
        # ***<module>.PhiraToAdofaiTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='关卡文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: [self._browse_file(self.entry_file, 'json'), self.refresh_file()]).pack(side=tk.LEFT, padx=5)
        frame_info = tb.Frame(self)
        frame_info.pack(anchor=tk.NW, padx=5, pady=5)
        self.label_info_bpm = tb.Label(frame_info, font=('', 12))
        self.label_info_bpm.pack(side=tk.LEFT, padx=5)
        self._refresh_info_label()
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='BPM倍率', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm_multi = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm_multi.pack(side=tk.LEFT, padx=5)
        self.entry_bpm_multi.insert(0, '1')
        self.var_rotate = tk.BooleanVar(value=False)
        cb_rotate = tb.Checkbutton(frame_settings, text='是否旋转', variable=self.var_rotate, bootstyle='round-toggle', width=12, padding=10)
        cb_rotate.pack(side=tk.LEFT, padx=5)
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def refresh_file(self):
        """刷新关卡信息"""
        file_path = self.entry_file.get()
        if not file_path:
            messagebox.showerror('错误', '请先选择关卡文件')
            return
        else:
            try:
                self.module.parse_phira_notes(file_path)
                with open(file_path, 'r', encoding='utf-8') as f:
                    level_data = json.load(f)
                if not level_data.get('BPMList') or not level_data['BPMList'][0].get('bpm'):
                    raise ValueError('BPM信息缺失')
                else:
                    if not level_data.get('META') or not level_data['META'].get('name'):
                        raise ValueError('关卡名称缺失')
                    else:
                        self.module.info['BPM'] = level_data['BPMList'][0]['bpm']
                        self.module.info['关卡名称'] = level_data['META']['name']
                        self._refresh_info_label()
            except Exception as e:
                messagebox.showerror('解析错误', f'解析音符时出错:\n{e}')
    def _refresh_info_label(self):
        """刷新信息标签"""
        info = ''
        for key, value in self.module.info.items():
            info += f'{key}: {value}\n'
        self.label_info_bpm.config(text=info)
    def execute(self):
        """执行生成功能"""
        try:
            file = self.entry_file.get()
            if not file:
                messagebox.showerror('错误', '请先选择关卡文件')
                return
            else:
                bpm_multi = float(self.entry_bpm_multi.get())
                if_spin = self.var_rotate.get()
                result, path = self.module.make(file, bpm_multi, if_spin)
                messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'生成关卡时出错:\n{e}')
            return
class JoinLevelMidspinTab(BaseTab):
    """关卡合并标签页"""
    def __init__(self, master):
        self.module = JoinLevelMidspinModule()
        super().__init__(master, 'JoinLevelMidspin')
    def create_widgets(self):
        frame_files = tb.Frame(self)
        frame_files.pack(anchor=tk.NW, padx=5, pady=5)
        self.files_text = tk.Text(frame_files, height=5, width=100)
        self.files_text.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_files, text='添加文件', command=self._add_file).pack(side=tk.LEFT, padx=5)
        tb.Button(frame_files, text='清除', command=self._clear_files).pack(side=tk.LEFT, padx=5)
        frame_info = tb.Frame(self)
        frame_info.pack(anchor=tk.NW, padx=5, pady=5)
        self.label_info_bpm = tb.Label(frame_info, font=('', 12))
        self.label_info_bpm.pack(side=tk.LEFT, padx=5)
        self._refresh_info_label()
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='BPM倍率', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm_multi = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm_multi.pack(side=tk.LEFT, padx=5)
        self.entry_bpm_multi.insert(0, '1')
        self.var_rotate = tk.BooleanVar(value=False)
        cb_rotate = tb.Checkbutton(frame_settings, text='是否旋转', variable=self.var_rotate, bootstyle='round-toggle', width=12, padding=10)
        cb_rotate.pack(side=tk.LEFT, padx=5)
        tb.Button(self, text='合并', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _add_file(self):
        """添加文件"""
        file_paths = filedialog.askopenfilenames(filetypes=[('ADOFAI 文件', '*.adofai'), ('所有文件', '*.*')], initialdir='.', title='选择ADOFAI文件')
        current_files = self.files_text.get(1.0, tk.END).strip().split('\n')
        current_files = [f for f in current_files if f]
        for file_path in file_paths:
            if file_path not in current_files:
                current_files.append(file_path)
        self.files_text.delete(1.0, tk.END)
        for f in current_files:
            self.files_text.insert(tk.END, f + '\n')
        if current_files:
            try:
                from Core import Parser
                self.module.info['BPM'] = float(Parser(current_files[0])()['settings']['bpm'])
                self._refresh_info_label()
            except Exception as e:
                logger.error(f'获取BPM信息失败: {e}')
    def _clear_files(self):
        """清除文件列表"""
        self.files_text.delete(1.0, tk.END)
        self.module.info['BPM'] = 0
        self._refresh_info_label()
    def _refresh_info_label(self):
        """刷新信息标签"""
        info = ''
        for key, value in self.module.info.items():
            info += f'{key}: {value}\n'
        self.label_info_bpm.config(text=info)
    def execute(self):
        """执行合并功能"""
        try:
            files = self.files_text.get(1.0, tk.END).strip().split('\n')
            files = [f for f in files if f]
            if not files:
                messagebox.showerror('错误', '请先添加关卡文件')
                return
            else:
                bpm_multi = float(self.entry_bpm_multi.get())
                if_spin = self.var_rotate.get()
                result, path = self.module.make(files, bpm_multi, if_spin)
                messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'合并关卡时出错:\n{e}')
class MusicToAdofaiTab(BaseTab):
    """音乐转关卡标签页"""
    def __init__(self, master):
        self.module = MusicToAdofaiModule()
        super().__init__(master, 'MusicToAdofai')
    def create_widgets(self):
        # ***<module>.MusicToAdofaiTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='音频文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: [self._browse_file(self.entry_file, 'wav')]).pack(side=tk.LEFT, padx=5)
        frame_info = tb.Frame(self)
        frame_info.pack(anchor=tk.NW, padx=5, pady=5)
        self.label_info_bpm = tb.Label(frame_info, font=('', 12))
        self.label_info_bpm.pack(side=tk.LEFT, padx=5)
        self._refresh_info_label()
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='初始BPM', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm.pack(side=tk.LEFT, padx=5)
        self.entry_bpm.insert(0, str(self.module.info['BPM']))
        tb.Label(frame_settings, text='采样精度(0.03很好了)', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_accuracy = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_accuracy.pack(side=tk.LEFT, padx=5)
        self.entry_accuracy.insert(0, '0.1')
        self.var_rotate = tk.BooleanVar(value=True)
        self.var_normalize_bpm = tk.BooleanVar(value=False)
        self.var_wavemap = tk.BooleanVar(value=False)
        cb_rotate = tb.Checkbutton(frame_settings, text='是否旋转', variable=self.var_rotate, bootstyle='round-toggle', width=12, padding=10)
        cb_rotate.pack(side=tk.LEFT, padx=5)
        cb_normalize = tb.Checkbutton(frame_settings, text='标准化BPM(测试)', variable=self.var_normalize_bpm, bootstyle='round-toggle', width=15, padding=10)
        cb_normalize.pack(side=tk.LEFT, padx=5)
        cb_wavemap = tb.Checkbutton(frame_settings, text='波形图谱(测试)', variable=self.var_wavemap, bootstyle='round-toggle', width=12, padding=10)
        cb_wavemap.pack(side=tk.LEFT, padx=5)
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def _refresh_info_label(self):
        """刷新信息标签"""
        info = ''
        for key, value in self.module.info.items():
            info += f'{key}: {value}\n'
        self.label_info_bpm.config(text=info)
    def execute(self):
        """执行生成功能"""
        try:
            audio_file = self.entry_file.get()
            if not audio_file:
                messagebox.showerror('错误', '请先选择音频文件')
                return
            else:
                initial_bpm = float(self.entry_bpm.get())
                accuracy = float(self.entry_accuracy.get())
                if_rotate = self.var_rotate.get()
                normalize_bpm = self.var_normalize_bpm.get()
                wavemap = self.var_wavemap.get()
                result, path = self.module.make(audio_file, initial_bpm, accuracy, if_rotate, normalize_bpm, wavemap)
                messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'生成关卡时出错:\n{e}')
class VibrationToWavTab(BaseTab):
    """振动转WAV标签页"""
    def __init__(self, master):
        self.module = AudioGenerator()
        super().__init__(master, 'VibrationToWav')
    def create_widgets(self):
        # ***<module>.VibrationToWavTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='振动数据文件', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: [self._browse_file(self.entry_file, 'txt')]).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='底鼓音频', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_kick = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_kick.pack(side=tk.LEFT, padx=5)
        self.entry_kick.insert(0, 'hit.wav')
        tb.Button(frame_settings, text='浏览', command=lambda *self: [self._browse_file(self.entry_kick, 'wav')]).pack(side=tk.LEFT, padx=5)
        tb.Label(frame_settings, text='输出文件名', font=('', 12)).pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_output = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_output.pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_output.insert(0, 'output.wav')
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def execute(self):
        """执行生成功能"""
        try:
            vibration_file = self.entry_file.get()
            if not vibration_file:
                messagebox.showerror('错误', '请先选择振动数据文件')
                return
            else:
                with open(vibration_file, 'r') as f:
                    vibration_times = [float(line.strip()) for line in f if line.strip()]
                if not vibration_times:
                    messagebox.showerror('错误', '振动数据文件为空')
                    return
                else:
                    kick_sound = self.entry_kick.get()
                    output_file = self.entry_output.get()
                    result = self.module.VibrationToWav(vibration_times, kick_sound, output_file)
                    messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'生成音频时出错:\n{e}')
class MidiToAdofaiLessTab(BaseTab):
    """MidiToAdofaiLess标签页"""
    def __init__(self, master):
        self.module = MidiToAdofaiLessModule()
        super().__init__(master, 'MidiToAdofaiLess')
    def create_widgets(self):
        # ***<module>.MidiToAdofaiLessTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='MIDI文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: [self._browse_file(self.entry_file, 'mid'), self.refresh_info_label()]).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='初始BPM', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm.pack(side=tk.LEFT, padx=5)
        self.entry_bpm.insert(0, '180')
        self.var_spin = tk.BooleanVar(value=True)
        cb_spin = tb.Checkbutton(frame_settings, text='是否旋转', variable=self.var_spin, bootstyle='round-toggle', width=12, padding=10)
        cb_spin.pack(side=tk.LEFT, padx=5)
        self.var_dedup = tk.BooleanVar(value=False)
        cb_dedup = tb.Checkbutton(frame_settings, text='是否去重', variable=self.var_dedup, bootstyle='round-toggle', width=12, padding=10)
        cb_dedup.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_settings, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
        self.label_bpm = tb.Label(self, text='关卡信息: -', font=('', 12))
        self.label_bpm.pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def refresh_info_label(self):
        """刷新关卡信息"""
        file = self.entry_file.get()
        if file and os.path.exists(file):
            try:
                bpm, note_count = self.module.get_midi_info(file)
                self.label_bpm.config(text=f'关卡信息: BPM={bpm}，音符数={note_count}')
                self.entry_bpm.delete(0, tk.END)
                self.entry_bpm.insert(0, str(bpm))
            except Exception as e:
                logger.error(f'获取MIDI信息失败: {e}')
                self.label_bpm.config(text='关卡信息: - （获取失败）')
        else:
            self.label_bpm.config(text='关卡信息: -')
    def execute(self):
        # irreducible cflow, using cdg fallback
        """执行生成功能"""
        # ***<module>.MidiToAdofaiLessTab.execute: Failure: Compilation Error
        file = self.entry_file.get()
        if not file:
            messagebox.showerror('错误', '请选择MIDI文件')
                return
            bpm = float(self.entry_bpm.get())
                if_spin = self.var_spin.get()
                if_dedup = self.var_dedup.get()
                results = self.module.make(file, bpm, if_spin, if_dedup)
                for result, path in results:
                    messagebox.showinfo('保存成功', result)
                except ValueError:
                    messagebox.showerror('错误', '初始BPM必须是数字')
                        return
                except Exception as e:
                        messagebox.showerror('错误', f'生成关卡时出错:\n{e}')
                                pass
class MidiToAdofaiTab(BaseTab):
    """MidiToAdofai标签页"""
    def __init__(self, master):
        self.module = MidiToAdofaiModule()
        super().__init__(master, 'MidiToAdofai')
    def create_widgets(self):
        # ***<module>.MidiToAdofaiTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='MIDI文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: [self._browse_file(self.entry_file, 'mid'), self.refresh_info_label()]).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='初始BPM', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm.pack(side=tk.LEFT, padx=5)
        self.entry_bpm.insert(0, '180')
        tb.Label(frame_settings, text='品质(1-100)', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_quality = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_quality.pack(side=tk.LEFT, padx=5)
        self.entry_quality.insert(0, '100')
        self.var_spin = tk.BooleanVar(value=True)
        cb_spin = tb.Checkbutton(frame_settings, text='是否旋转', variable=self.var_spin, bootstyle='round-toggle', width=12, padding=10)
        cb_spin.pack(side=tk.LEFT, padx=5)
        self.var_normalize_bpm = tk.BooleanVar(value=False)
        cb_normalize = tb.Checkbutton(frame_settings, text='标准化BPM(测试)', variable=self.var_normalize_bpm, bootstyle='round-toggle', width=15, padding=10)
        cb_normalize.pack(side=tk.LEFT, padx=5)
        self.var_wavemap = tk.BooleanVar(value=False)
        cb_wavemap = tb.Checkbutton(frame_settings, text='波形图谱(测试)', variable=self.var_wavemap, bootstyle='round-toggle', width=12, padding=10)
        cb_wavemap.pack(side=tk.LEFT, padx=5)
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
        self.label_bpm = tb.Label(self, text='关卡信息: -', font=('', 12))
        self.label_bpm.pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def refresh_info_label(self):
        """刷新关卡信息"""
        file = self.entry_file.get()
        if file and os.path.exists(file):
            try:
                bpm, note_count = self.module.get_midi_info(file)
                self.label_bpm.config(text=f'关卡信息: BPM={bpm}，音符数={note_count}')
                self.entry_bpm.delete(0, tk.END)
                self.entry_bpm.insert(0, str(bpm))
            except Exception as e:
                logger.error(f'获取MIDI信息失败: {e}')
                self.label_bpm.config(text='关卡信息: - （获取失败）')
        else:
            self.label_bpm.config(text='关卡信息: -')
    def execute(self):
        # irreducible cflow, using cdg fallback
        """执行生成功能"""
        # ***<module>.MidiToAdofaiTab.execute: Failure: Compilation Error
        file = self.entry_file.get()
        if not file:
            messagebox.showerror('错误', '请选择MIDI文件')
                return
            quality = int(self.entry_quality.get())
            if quality < 1 or quality > 100:
                raise ValueError('品质必须是1-100之间的整数')
                    bpm = float(self.entry_bpm.get())
                        if_spin = self.var_spin.get()
                        if_gnrbpm = self.var_normalize_bpm.get()
                        if_wavemap = self.var_wavemap.get()
                        results = self.module.make(file, bpm, quality, if_spin, if_gnrbpm, if_wavemap)
                        for result, path in results:
                            messagebox.showinfo('保存成功', result)
                except ValueError as e:
                        messagebox.showerror('错误', str(e))
                        except ValueError:
                            messagebox.showerror('错误', '初始BPM必须是数字')
                except Exception as e:
                        messagebox.showerror('错误', f'生成关卡时出错:\n{e}')
class MidiToAdofaiNewTab(BaseTab):
    """MidiToAdofaiNew标签页"""
    def __init__(self, master):
        self.module = MidiToAdofaiNewModule()
        super().__init__(master, 'MidiToAdofaiNew')
    def create_widgets(self):
        # ***<module>.MidiToAdofaiNewTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='MIDI文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: self._browse_file(self.entry_file, 'mid')).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='初始BPM', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_bpm = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_bpm.pack(side=tk.LEFT, padx=5)
        self.entry_bpm.insert(0, '180')
        tb.Label(frame_settings, text='品质(1-100)', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_quality = tb.Entry(frame_settings, font=('', 12), width=10)
        self.entry_quality.pack(side=tk.LEFT, padx=5)
        self.entry_quality.insert(0, '100')
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def execute(self):
        # irreducible cflow, using cdg fallback
        """执行生成功能"""
        # ***<module>.MidiToAdofaiNewTab.execute: Failure: Compilation Error
        file = self.entry_file.get()
        if not file:
            messagebox.showerror('错误', '请选择MIDI文件')
                return
            quality = int(self.entry_quality.get())
            if quality < 1 or quality > 100:
                raise ValueError('品质必须是1-100之间的整数')
                    bpm = float(self.entry_bpm.get())
                        results = self.module.make(file, bpm, quality)
                        for result, path in results:
                            messagebox.showinfo('保存成功', result)
                except ValueError as e:
                        messagebox.showerror('错误', str(e))
                        except ValueError:
                            messagebox.showerror('错误', '初始BPM必须是数字')
                except Exception as e:
                        messagebox.showerror('错误', f'生成关卡时出错:\n{e}')
class AdofaiToHitSoundTab(BaseTab):
    """AdofaiToHitSound标签页"""
    def __init__(self, master):
        self.module = AdofaiToHitSoundModule()
        super().__init__(master, 'AdofaiToHitSound')
    def create_widgets(self):
        # ***<module>.AdofaiToHitSoundTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='谱面文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: self._browse_file(self.entry_file, 'adofai')).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='底鼓音频', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_kick = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_kick.pack(side=tk.LEFT, padx=5)
        self.entry_kick.insert(0, 'hit.wav')
        tb.Button(frame_settings, text='浏览', command=lambda *self: self._browse_file(self.entry_kick, 'wav')).pack(side=tk.LEFT, padx=5)
        tb.Label(frame_settings, text='输出文件名', font=('', 12)).pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_output = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_output.pack(side=tk.LEFT, padx=5, pady=5)
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def execute(self):
        """执行生成功能"""
        try:
            file = self.entry_file.get()
            if not file:
                messagebox.showerror('错误', '请选择谱面文件')
                return
            else:
                kick_sound = self.entry_kick.get()
                output_file = self.entry_output.get().strip()
                results = self.module.make(file, kick_sound, output_file if output_file else None)
                for result, path in results:
                    messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'生成音频时出错:\n{e}')
class WavToHitSoundTab(BaseTab):
    """WavToHitSound标签页"""
    def __init__(self, master):
        self.module = WavToHitSoundModule()
        super().__init__(master, 'WavToHitSound')
    def create_widgets(self):
        # ***<module>.WavToHitSoundTab.create_widgets: Failure: Different bytecode
        frame_file = tb.Frame(self)
        frame_file.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_file, text='音频文件路径', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_file = tb.Entry(frame_file, font=('', 10), width=100)
        self.entry_file.pack(side=tk.LEFT, padx=5)
        tb.Button(frame_file, text='浏览', command=lambda *self: self._browse_file(self.entry_file, 'wav')).pack(side=tk.LEFT, padx=5)
        frame_settings = tb.Frame(self)
        frame_settings.pack(anchor=tk.NW, padx=5, pady=5)
        tb.Label(frame_settings, text='底鼓音频', font=('', 12)).pack(side=tk.LEFT, padx=5)
        self.entry_kick = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_kick.pack(side=tk.LEFT, padx=5)
        self.entry_kick.insert(0, 'hit.wav')
        tb.Button(frame_settings, text='浏览', command=lambda *self: self._browse_file(self.entry_kick, 'wav')).pack(side=tk.LEFT, padx=5)
        tb.Label(frame_settings, text='输出文件名', font=('', 12)).pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_output = tb.Entry(frame_settings, font=('', 10), width=50)
        self.entry_output.pack(side=tk.LEFT, padx=5, pady=5)
        self.var_create_level = tk.BooleanVar(value=False)
        cb_create_level = tb.Checkbutton(frame_settings, text='生成谱面', variable=self.var_create_level, bootstyle='round-toggle', width=12, padding=10)
        cb_create_level.pack(side=tk.LEFT, padx=5, pady=5)
        tb.Button(self, text='生成', command=self.execute).pack(anchor=tk.NW, padx=5)
    def _browse_file(self, entry, suf):
        """浏览文件"""
        file_path = filedialog.askopenfilename(filetypes=[(f'{suf.upper()} 文件', f'.*{suf}'), ('所有文件', '*.*')], initialdir='.', title=f'选择{suf.upper()}文件')
        if file_path:
            entry.delete(0, tk.END)
            entry.insert(0, file_path)
    def execute(self):
        """执行生成功能"""
        try:
            file = self.entry_file.get()
            if not file:
                messagebox.showerror('错误', '请选择音频文件')
                return
            else:
                kick_sound = self.entry_kick.get()
                output_file = self.entry_output.get().strip()
                create_level = self.var_create_level.get()
                results = self.module.make(file, kick_sound, output_file if output_file else None, create_level)
                for result, path in results:
                    messagebox.showinfo('保存成功', result)
        except Exception as e:
            messagebox.showerror('错误', f'生成音频时出错:\n{e}')
class MainWindow(tb.Window):
    """主窗口类"""
    def __init__(self):
        super().__init__(themename='darkly')
        self.title('PTA工具箱 v3.0')
        self.geometry('1200x600')
        self.notebook = tb.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.phira_tab = PhiraToAdofaiTab(self.notebook)
        self.join_tab = JoinLevelMidspinTab(self.notebook)
        self.music_tab = MusicToAdofaiTab(self.notebook)
        self.vibration_tab = VibrationToWavTab(self.notebook)
        self.midi_less_tab = MidiToAdofaiLessTab(self.notebook)
        self.midi_tab = MidiToAdofaiTab(self.notebook)
        self.midi_new_tab = MidiToAdofaiNewTab(self.notebook)
        self.adofai_to_hitsound_tab = AdofaiToHitSoundTab(self.notebook)
        self.wav_to_hitsound_tab = WavToHitSoundTab(self.notebook)
        self.notebook.add(self.phira_tab, text='PhiraToAdofai')
        self.notebook.add(self.join_tab, text='JoinLevelMidspin')
        self.notebook.add(self.music_tab, text='MusicToAdofai')
        self.notebook.add(self.midi_less_tab, text='MidiToAdofaiLess')
        self.notebook.add(self.midi_tab, text='MidiToAdofai')
        self.notebook.add(self.midi_new_tab, text='MidiToAdofaiNew')
        self.notebook.add(self.adofai_to_hitsound_tab, text='AdofaiToHitSound')
        self.notebook.add(self.wav_to_hitsound_tab, text='WavToHitSound')
        self.notebook.add(self.vibration_tab, text='VibrationToWav')
        self.status_var = tk.StringVar(value='就绪')
        self.status_bar = tb.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    def update_status(self, message):
        """更新状态栏"""
        self.status_var.set(message)
        self.update_idletasks()
def main():
    while True:
        Validate = Verify()
        if Validate.get_state():
            from UI import MainWindow
            root = MainWindow()
            root.mainloop()
            break