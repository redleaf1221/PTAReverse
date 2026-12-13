# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'Core\\Scripter.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

class Scripter:
    def __init__(self, data):
        self.DATA = data
    def normalize_degree(self, degree):
        degree = degree % 360
        if degree == 0:
            return 360
        else:
            return degree
    def convert_pathData_to_angleData(self, pathData):
        angleData = []
        for c in str(pathData):
            if c == 'R':
                angleData.append(0)
            else:
                if c == 'L':
                    angleData.append(180)
                else:
                    if c == 'U':
                        angleData.append(90)
                    else:
                        if c == 'D':
                            angleData.append((-90))
                        else:
                            if c == 'E':
                                angleData.append(45)
                            else:
                                if c == 'Q':
                                    angleData.append(135)
                                else:
                                    if c == 'Z':
                                        angleData.append((-135))
                                    else:
                                        if c == 'C':
                                            angleData.append((-45))
                                        else:
                                            if c == 'J':
                                                angleData.append(30)
                                            else:
                                                if c == 'T':
                                                    angleData.append(60)
                                                else:
                                                    if c == 'G':
                                                        angleData.append(120)
                                                    else:
                                                        if c == 'H':
                                                            angleData.append(150)
                                                        else:
                                                            if c == 'N':
                                                                angleData.append((-150))
                                                            else:
                                                                if c == 'F':
                                                                    angleData.append((-120))
                                                                else:
                                                                    if c == 'B':
                                                                        angleData.append((-60))
                                                                    else:
                                                                        if c == 'M':
                                                                            angleData.append((-30))
                                                                        else:
                                                                            if c == 'p':
                                                                                angleData.append(15)
                                                                            else:
                                                                                if c == 'A':
                                                                                    angleData.append((-15))
                                                                                else:
                                                                                    if c == 'Y':
                                                                                        angleData.append((-75))
                                                                                    else:
                                                                                        if c == 'V':
                                                                                            angleData.append((-105))
                                                                                        else:
                                                                                            if c == 'x':
                                                                                                angleData.append((-165))
                                                                                            else:
                                                                                                if c == 'W':
                                                                                                    angleData.append(165)
                                                                                                else:
                                                                                                    if c == 'q':
                                                                                                        angleData.append(105)
                                                                                                    else:
                                                                                                        if c == 'o':
                                                                                                            angleData.append(75)
                                                                                                        else:
                                                                                                            if c == '!':
                                                                                                                angleData.append(999)
                                                                                                            else:
                                                                                                                if c == '5':
                                                                                                                    angleData.append(angleData[(-1)] + 72)
                                                                                                                else:
                                                                                                                    if c == '6':
                                                                                                                        angleData.append(angleData[(-1)] - 72)
                                                                                                                    else:
                                                                                                                        if c == '7':
                                                                                                                            angleData.append(angleData[(-1)] + 51.42857142857143)
                                                                                                                        else:
                                                                                                                            if c == '8':
                                                                                                                                angleData.append(angleData[(-1)] - 51.42857142857143)
                                                                                                                            else:
                                                                                                                                print(c)
                                                                                                                                raise
        return angleData
    def get_event(self):
        if 'angleData' in self.DATA.keys():
            angleData = self.DATA['angleData']
        else:
            angleData = self.convert_pathData_to_angleData(self.DATA['pathData'])
        angleData = [0] + angleData
        action_Hold = [-1] * len(angleData)
        action_SetSpeed = [None] * len(angleData)
        action_Twirl = [False] * len(angleData)
        action_Pause = [0] * len(angleData)
        action_MultiPlanet = [False] * len(angleData)
        action_FreeRoam = [0] * len(angleData)
        action_Multitap = [1] * len(angleData)
        action_Bot = [False] * len(angleData)
        always_Bot = False
        last_Bot_floor = 0
        always_Multi = False
        last_Multi_floor = 0
        bpm = float(self.DATA['settings']['bpm'])
        for action in self.DATA['actions']:
            i = 0
            floor = int(action['floor'])
            if action['eventType'] == 'SetSpeed':
                if action['speedType'] == 'Multiplier':
                    bpm = bpm * action['bpmMultiplier']
                else:
                    bpm = float(action['beatsPerMinute'])
                action_SetSpeed[floor] = bpm
            if action['eventType'] == 'Twirl':
                action_Twirl[floor] = True
            if action['eventType'] == 'Pause':
                action_Pause[floor] = float(action['duration'])
            if action['eventType'] == 'FreeRoam':
                action_FreeRoam[floor] = float(action['duration'] - 1)
            if action['eventType'] == 'Hold':
                action_Hold[floor] = float(action['duration'] * 2)
            if action['eventType'] == 'Multitap':
                action_Multitap[floor] = int(action['taps'])
            if action['eventType'] == 'MultiPlanet':
                if action['planets'] == 'ThreePlanets':
                    always_Multi = True
                    last_Multi_floor = floor
                else:
                    always_Multi = False
                    last_Multi_floor = floor
            if always_Multi:
                if action_MultiPlanet[floor] == False:
                    for i in range(len(angleData) - last_Multi_floor):
                        action_MultiPlanet[last_Multi_floor + i] = True
            else:
                if action_MultiPlanet[floor] == True:
                    for i in range(len(angleData) - last_Multi_floor):
                        action_MultiPlanet[last_Multi_floor + i] = False
            if action['eventType'] == 'AutoPlayTiles':
                if action['enabled'] == True:
                    always_Bot = True
                    last_Bot_floor = floor
                else:
                    always_Bot = False
                    last_Bot_floor = floor
            if always_Bot:
                if action_Bot[floor] == False:
                    for i in range(len(angleData) - last_Bot_floor):
                        action_Bot[last_Bot_floor + i] = True
            else:
                if action_Bot[floor] == True:
                    for i in range(len(angleData) - last_Bot_floor):
                        action_Bot[last_Bot_floor + i] = False
        pitch = float(self.DATA['settings']['pitch'])
        all_data = [bpm, action_SetSpeed, action_Twirl, action_Pause, action_Hold, action_MultiPlanet, action_FreeRoam, pitch, action_Multitap, action_Bot]
        return all_data
    def get_ks(self):
        if 'angleData' in self.DATA.keys():
            angleData = self.DATA['angleData']
        else:
            angleData = self.convert_pathData_to_angleData(self.DATA['pathData'])
        all_data = self.get_event()
        action_SetSpeed, action_Twirl, action_Pause, action_MultiPlanet, action_FreeRoam, action_Multitap, pitch, action_Hold, action_Bot = (all_data[1], all_data[2], all_data[3], all_data[5], all_data[6], all_data[8], all_data[7], all_data[4], all_data[9])
        angleData = [0] + angleData
        spin = (-1)
        bpm = float(self.DATA['settings']['bpm'])
        Script = []
        bpm_list = []
        floor_tile = None
        real_Hold = 0
        real_Bot = 0
        for i in range(len(angleData) - 1):
            if action_Twirl[i]:
                spin *= (-1)
            if action_SetSpeed[i]:
                bpm = action_SetSpeed[i]
            if action_Hold[i + 1] >= 0:
                real_Hold = action_Hold[i + 1] * 6000 / bpm / pitch
            if action_Multitap[i] > 1:
                for j in range(action_Multitap[i] - 1):
                    Script.append([0, 'c'])
                    bpm_list.append(bpm)
            if angleData[i + 1] == 999:
                floor_tile = angleData[i]
                continue
            else:
                if angleData[i] == 999:
                    pass
                else:
                    floor_tile = angleData[i] + 180
                next_tile = round(angleData[i + 1], 5)
                degree = self.normalize_degree(spin * (next_tile - floor_tile))
                diff_degree = angleData[i + 1] - angleData[i]
                if diff_degree % 360 == 180 and diff_degree > 0 and (action_Pause[i] >= 1):
                            action_Pause[i] -= 1
                if action_MultiPlanet[i]:
                    degree -= 60
                    if degree < 0:
                        degree = 300 - degree
                delay = float(100 * (degree + (action_Pause[i] + action_FreeRoam[i]) * 180) / bpm / pitch / 3)
                bpm_list.append(bpm)
                if action_Bot[i + 1]:
                    real_Bot += delay
                    continue
                else:
                    delay += real_Bot
                    real_Bot = 0
                    if action_Hold[i + 1] >= 0:
                        delay += real_Hold
                        Script.append([delay, 'd'])
                        real_Hold = 0
                    else:
                        if action_Hold[i] >= 0:
                            Script.append([delay, 'u'])
                        else:
                            Script.append([delay, 'c'])
        return (Script, bpm_list)