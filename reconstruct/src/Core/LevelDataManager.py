# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Core\\LevelDataManager.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import json
import re
import html
class LevelDataManager:
    """管理关卡数据的工具类"""
    @staticmethod
    def repair_json(json_text):
        if json_text.startswith('﻿'):
            json_text = json_text[1:]
        try:
            data = json.loads(json_text)
            return json.dumps(data, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as e:
            pass
        else:
            pass
        repaired = json_text
        repaired = re.sub(',\\s*([}\\]])', '\\1', repaired)
        open_braces = repaired.count('{') - repaired.count('}')
        open_brackets = repaired.count('[') - repaired.count(']')
        if open_braces > 0:
            repaired += '}' * open_braces
        if open_brackets > 0:
            repaired += ']' * open_brackets
        stack = []
        for i, char in enumerate(repaired):
            if char == '{':
                stack.append(('}', i))
            else:
                if char == '[':
                    stack.append((']', i))
                else:
                    if (char == '}' or char == ']') and stack and (stack[(-1)][0] == char):
                                stack.pop()
        for char, _ in reversed(stack):
            repaired += char
        try:
            data = json.loads(repaired)
            return json.dumps(data, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as e:
            pass
        else:
            pass
        repaired = json_text.replace('\n', '').replace(' ', '').replace('\t', '').replace(',,', ',').replace(',]', ']').replace(',}', '}').replace(']\"', '],\"')
        try:
            data = json.loads(repaired)
            return json.dumps(data, indent=2, ensure_ascii=False)
        except json.JSONDecodeError as e:
            return repaired
    @staticmethod
    def clean_html_tags(text):
        """从文本中移除HTML/CSS标签"""
        if not isinstance(text, str):
            return text
        else:
            text = html.unescape(text)
            text = re.sub('<color=[^>]*>', '', text)
            text = re.sub('<size=[^>]*>', '', text)
            text = re.sub('</?(color|size|b|i|u|br)[^>]*>', '', text, flags=re.IGNORECASE)
            text = re.sub('<[^>]+>', '', text)
            return text.strip()
    @staticmethod
    def sanitize_filename(name):
        """移除文件名中的非法字符"""
        if not name:
            return '未知关卡'
        else:
            return re.sub('[<>:/\\\\|?*]', '', name).strip()