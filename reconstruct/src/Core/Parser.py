# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Core\\Parser.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

from .LevelDataManager import LevelDataManager
import json
class Parser:
    def __init__(self, file_path):
        with open(file_path, 'r', encoding='utf-8-sig') as file:
            self.content = file.read()
        self.Data = self.parse(self.content)
        self.clean_data()
    def __call__(self):
        return self.Data
    def parse(self, data):
        data = LevelDataManager.repair_json(data)
        return json.loads(data)
    def clean_data(self):
        """清理数据中的HTML/CSS标签"""
        for key in ['song', 'artist', 'author']:
            if key in self.Data['settings'] and isinstance(self.Data['settings'][key], str):
                    self.Data['settings'][key] = LevelDataManager.clean_html_tags(self.Data['settings'][key])