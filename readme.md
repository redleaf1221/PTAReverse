# PTA Reverse

对`PTA工具箱`的逆向分析,包含密钥验证破解与算法分析,~~但未具体分析密钥算法~~.

现在分析了,见[blog](https://redleaf1221.github.io/2026/12/12/Projects/PTA%E5%B7%A5%E5%85%B7%E7%AE%B1%E9%80%86%E5%90%91-Cython%E4%B8%8Etracing/).

重度LLM辅助.

本次逆向的目标可在[Leaked-翼龙](https://space.bilibili.com/616045770)的粉丝群`132292540`中找到,此处不做二次分发.

### Ready

> [【冰与火之舞丨Wav转谱】全球第一物量 Bad Apple 7328796物量](https://www.bilibili.com/video/BV1dUAmexEKW) 2025-02-23 17:55:43
> 
> 什么,原来早在我的[NanoSynth](https://github.com/redleaf1221/NanoSynth)之前,就有人做过纳米采音了?
> 
> 我必须立刻加群看看这是什么东西.
> 
> 靠,怎么要密钥?
> 
> 逆向?启动!

### Get

首先来分析`PTA工具箱-vSu1.0.7z`

```
❯ Show-Tree -ShowLeaf -Depth 2
D:\code\reverse-engineer\PTA-adofai\PTA工具箱-vSu1.0-org
├──_internal
│  ├──Core
│  ├──Cython
...很多python库...
│  ├──base_library.zip
│  ├──Demo.pyd
│  ├──Entry.pyd
│  ├──python3.dll
│  ├──python312.dll
│  ├──UI.pyd
│  └──zlib1.dll
└──Entry.exe
```

可以判断出这是pyinstaller的文件结构,使用了--onedir参数.

注意到它使用了Cython进行编译,这些`.pyd`模块会很难分析.

我们直接利用_internal中的python环境起一个REPL,便可利用python的内省能力快乐地探索pyd模块.

首先用pyinstxtractor解包Entry.exe,这里会包含所有纯python模块,把`PYZ.pyz_extracted`里的所有东西放到_internal目录下补齐环境

随后与目标保持一致,用pyinstaller的onedir模式编译hack.py,也要注意python版本.

打开`hack.exe`,现在我们可以直接import Demo了...别忘了加上`TCL_LIBRARY`,`TK_LIBRARY`两个环境变量.

### Set

TL;DR 总之只需要patch一些函数,写入一些属性,就成功拿下了密钥验证部分.

我把这部分代码整理成了两个`boot_crack.py`,只需要`import boot_crack`就完工了.

刚才分析的是1.0版本,对于3.0版本(`PTA工具箱-v3.0.zip`)也是同理.

> 但是我们还不知道算法是什么啊!
> 
> 靠.我不想用IDA分析`.pyd`.
 
类比对于VMProtect的分析思路,我们可以采取定位传入传出调用的方式,侧面理解相关逻辑.

于是可以写出(LLM写的)`boot_tracer.py`和`proxy_tracer.py`,
如你所见,它们通过monkey patch,在`.pyd`内部的函数插桩,从而可以分析出具体逻辑.

初版`boot_tracer.py`完全由Gemini 3 Pro生成,
而改版`proxy_tracer.py`基于pypi上的项目[call-tracer](https://pypi.org/project/call-tracer/)(MIT协议),
经DeepSeek V4 Pro和Gemini 3 Pro二改而成.

### Go

我们主要关注的是`MusicToAdofai_Playable`(音频转ADOFAI谱面)和`WavToHitSound`(音频转打击音)两个~~和我的项目重合的~~功能.

详细的Tracing见`MusicToAdofai_Playable.txt`和`WavToHitSound.txt`,这里简要描述算法:

`MusicToAdofai_Playable`采用`librosa.util.peak_pick()`对传入的PCM波形数据进行寻峰,随后采样点转时间戳,时间戳转谱面.

`WavToHitSound`用`np.where()`寻找所有振幅大于0.1的采样点,随后在所有这样的采样点上叠加一个打击音(的同时没有使用卷积进行优化),
然后做一个堪称抽象的EQ.切掉200~2000Hz,然后把2000Hz以上增强30dB,我只能说我不理解.

总的来看,这些算法侧面展现了作者很有可能没学过DSP(尽管我也没有).

就这样,跑路了.

## LICENSE

AGPL-3.0
