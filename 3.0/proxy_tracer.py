import sys
import pathlib
import functools
import inspect
import os
import threading
import colorama
from colorama import Fore, Style
from types import FrameType


def _should_read_locals(frame: FrameType) -> bool:
    """检查当前帧是否允许读取 f_locals, 避免污染 Numba/JIT 等敏感模块的状态"""
    path = frame.f_code.co_filename
    return not any(f in path for f in tracer.no_locals_filters)


def _get_frame_info(frame: FrameType):
    """从帧中提取路径、行号、类/函数名及局部变量"""
    class_name = ''
    f_locals = {}

    # 只有不在 no_locals_filters 中的模块才安全地读取 f_locals
    if _should_read_locals(frame):
        try:
            f_locals = frame.f_locals
            if 'self' in f_locals and f_locals['self'] is not None:
                class_name = f_locals['self'].__class__.__name__ + '.'
            elif 'cls' in f_locals and f_locals['cls'] is not None:
                cls_val = f_locals['cls']
                if hasattr(cls_val, '__name__'):
                    class_name = cls_val.__name__ + '.'
        except Exception:
            f_locals = {}

    return {
        'path': frame.f_code.co_filename,
        'line': frame.f_lineno,
        'name': class_name + frame.f_code.co_name,
        'args': f_locals
    }


def _is_parent_method_call(frame: FrameType):
    if not _should_read_locals(frame):
        return False
    try:
        if 'self' in frame.f_locals:
            self_instance = frame.f_locals['self']
            if self_instance is not None:
                current_class = self_instance.__class__
                for base_class in current_class.__bases__:
                    if hasattr(base_class, frame.f_code.co_name):
                        return True
    except Exception:
        pass
    return False


def _shorten_value(value, max_len=200):
    """安全截短值，防止刷屏"""
    try:
        s = repr(value)
    except Exception:
        s = f'<{type(value).__name__}>'
    if len(s) > max_len:
        if isinstance(value, (list, tuple)):
            return f'{s[:80]}...] (len={len(value)})'
        try:
            import numpy as np
            if isinstance(value, np.ndarray):
                return f'np.ndarray(shape={value.shape}, dtype={value.dtype})'
        except ImportError:
            pass
        return s[:max_len] + '...'
    return s


def _get_func_info(func):
    """获取函数的定义文件和行号，兼容没有 __code__ 的 Cython 函数"""
    try:
        return {
            'path': func.__code__.co_filename,
            'line': func.__code__.co_firstlineno,
        }
    except AttributeError:
        try:
            module = inspect.getmodule(func)
            if module:
                file = getattr(module, '__file__', None)
                if file:
                    return {'path': file, 'line': 0}
        except Exception:
            pass
    return {'path': '?', 'line': 0}


def _extract_args(func, *args, **kwargs):
    """尽可能安全地提取参数名-值映射，失败则使用 arg0, arg1..."""
    try:
        sig = inspect.signature(func)
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        return dict(bound.arguments)
    except Exception:
        d = {}
        for i, val in enumerate(args):
            d[f'arg{i}'] = val
        d.update(kwargs)
        return d


class tracer:
    # ---------- 配置 ----------
    DEFAULT_PATH_CUTS = [str(pathlib.Path().resolve()), 'site-packages']
    DEFAULT_PATH_FILTERS = ['frozen importlib']
    # 【新增配置】默认禁止读取 f_locals 的敏感模块/库列表，防止干扰 JIT/动态代码逻辑
    DEFAULT_NO_LOCALS_FILTERS = [
        'numba', 
        'lazy_loader', 
        'llvmlite', 
        'importlib', 
        'pkg_resources', 
        'ctypes',
        'ssl'
    ]

    max_depth = 4
    path_cuts = DEFAULT_PATH_CUTS
    path_filters = DEFAULT_PATH_FILTERS
    no_locals_filters = DEFAULT_NO_LOCALS_FILTERS
    is_show_args = False
    path_whitelist = []
    realtime_print = False
    hidden_paths = set()
    caller_filter_paths = ['importlib', 'functools', 'inspect']

    _self_module_path = os.path.abspath(__file__)
    hidden_paths = {_self_module_path}

    # ---------- 状态 ----------
    history = []
    depth = 0
    step = 0
    _tracing_active = False
    _pause_recording = False
    call_stack = threading.local()

    def __init__(self, func):
        colorama.init()
        self.func = func

    def __call__(self, *args, **kwargs):
        tracer.history = []
        tracer.depth = 0
        tracer.step = 0
        tracer._tracing_active = True

        sys.settrace(self.trace_function_calls)
        try:
            return self.func(*args, **kwargs)
        finally:
            sys.settrace(None)
            tracer._tracing_active = False
            if not tracer.realtime_print:
                self._print()

    @classmethod
    def start(cls):
        cls.history = []
        cls.depth = 0
        cls.step = 0
        cls._tracing_active = True
        sys.settrace(cls.trace_function_calls)

    @classmethod
    def end(cls):
        sys.settrace(None)
        cls._tracing_active = False
        if not cls.realtime_print:
            cls._print()

    # ---------- 配置方法 ----------
    @classmethod
    def set_max_depth(cls, max_depth):
        cls.max_depth = max_depth

    @classmethod
    def set_path_cuts(cls, path_cuts):
        cls.path_cuts = cls.DEFAULT_PATH_CUTS + path_cuts

    @classmethod
    def set_path_filters(cls, path_filters):
        cls.path_filters = cls.DEFAULT_PATH_FILTERS + path_filters

    @classmethod
    def set_no_locals_filters(cls, filters):
        """支持自定义添加禁止读取 f_locals 的模块路径关键字"""
        cls.no_locals_filters = cls.DEFAULT_NO_LOCALS_FILTERS + filters

    @classmethod
    def set_path_whitelist(cls, whitelist):
        cls.path_whitelist = whitelist

    @classmethod
    def set_show_args(cls, is_show_args):
        cls.is_show_args = is_show_args

    @classmethod
    def set_realtime_print(cls, enable: bool):
        cls.realtime_print = enable

    @classmethod
    def add_hidden_module(cls, path: str):
        cls.hidden_paths.add(os.path.abspath(path))

    @classmethod
    def set_caller_filter_paths(cls, paths):
        cls.caller_filter_paths = paths

    # ---------- 隐藏模块判断 ----------
    @staticmethod
    def _is_hidden(file_path: str):
        abs_path = os.path.abspath(file_path)
        return any(abs_path == hp or abs_path.startswith(hp + os.sep) for hp in tracer.hidden_paths)

    @staticmethod
    def _get_effective_caller(frame: FrameType):
        f = frame
        while f:
            path = f.f_code.co_filename
            if tracer._is_hidden(path):
                if hasattr(tracer.call_stack, 'stack') and tracer.call_stack.stack:
                    return tracer.call_stack.stack[-1][1]
                f = f.f_back
                continue
            if any(skip in path for skip in tracer.caller_filter_paths):
                f = f.f_back
                continue
            break
        if f:
            return _get_frame_info(f)
        return None

    # ---------- 内部调用栈管理 ----------
    @classmethod
    def _init_call_stack(cls):
        if not hasattr(cls.call_stack, 'stack'):
            cls.call_stack.stack = []

    @classmethod
    def _push_call(cls, caller_info, callee_info):
        cls._init_call_stack()
        cls.call_stack.stack.append((caller_info, callee_info))

    @classmethod
    def _pop_call(cls):
        if hasattr(cls.call_stack, 'stack') and cls.call_stack.stack:
            return cls.call_stack.stack.pop()
        return (None, None)

    # ---------- 手动事件（代理包装器使用） ----------
    @classmethod
    def _manual_call(cls, callee_name, callee_path, callee_line, args, caller_info=None):
        if caller_info is None:
            try:
                frame = sys._getframe(2)
                caller_info = cls._get_effective_caller(frame)
            except ValueError:
                pass

        callee_info = {
            'path': callee_path,
            'line': callee_line,
            'name': callee_name,
            'args': args
        }

        cls._push_call(caller_info, callee_info)

        if cls.depth <= cls.max_depth:
            record = (cls.step, cls.depth, 'call', caller_info, callee_info, False)
            cls.history.append(record)
            if cls.realtime_print:
                cls._print_event(*record)
        cls.depth += 1
        cls.step += 1

    @classmethod
    def _manual_return(cls, retval, callee_name, callee_path, callee_line):
        cls.depth -= 1
        if cls.depth < 0:
            cls.depth = 0
        caller_info, _ = cls._pop_call()

        callee_info = {
            'path': callee_path,
            'line': callee_line,
            'name': callee_name,
            'args': {},
            'retval': retval
        }

        if cls.depth <= cls.max_depth:
            record = (cls.step, cls.depth, 'return', caller_info, callee_info, False)
            cls.history.append(record)
            if cls.realtime_print:
                cls._print_event(*record)
        cls.step += 1

    # ---------- 全局 trace 回调 ----------
    @staticmethod
    def trace_function_calls(frame: FrameType, event: str, arg):
        if tracer._pause_recording:
            return tracer.trace_function_calls

        if event not in ('call', 'return'):
            return tracer.trace_function_calls

        callee = _get_frame_info(frame)
        callee_hidden = tracer._is_hidden(callee['path'])
        if callee_hidden:
            return tracer.trace_function_calls

        if frame.f_back and tracer._is_hidden(frame.f_back.f_code.co_filename):
            if _should_read_locals(frame.f_back):
                if '_info' in frame.f_back.f_locals:
                    info = frame.f_back.f_locals['_info']
                    if frame.f_code.co_filename == info['path'] and frame.f_code.co_firstlineno == info['line']:
                        return tracer.trace_function_calls

        effective_caller = tracer._get_effective_caller(frame.f_back) if frame.f_back else None

        if effective_caller and any(f in effective_caller['path'] or f in callee['path'] for f in tracer.path_filters):
            return tracer.trace_function_calls
            
        if tracer.path_whitelist:
            if effective_caller:
                if not any(w in effective_caller['path'] for w in tracer.path_whitelist) and not any(w in callee['path'] for w in tracer.path_whitelist):
                    return tracer.trace_function_calls
            else:
                if not any(w in callee['path'] for w in tracer.path_whitelist):
                    return tracer.trace_function_calls

        if event == 'return':
            tracer.depth -= 1

        if event == 'return':
            callee['retval'] = arg

        if tracer.depth <= tracer.max_depth:
            record = (tracer.step, tracer.depth, event, effective_caller, callee, _is_parent_method_call(frame))
            tracer.history.append(record)
            if tracer.realtime_print:
                tracer._print_event(*record)

        if event == 'call':
            tracer.depth += 1

        tracer.step += 1
        return tracer.trace_function_calls

    # ---------- 事件打印 ----------
    @staticmethod
    def _print_event(step, depth, event, caller, callee, is_parent_call):
        indent = '|   ' * depth
        prefix = f"{str(step).rjust(4)} {str(depth).rjust(5)} {indent}"
        prefix_empty = ' ' * len(f"{str(step).rjust(4)} {str(depth).rjust(5)} ") + indent
        
        if isinstance(callee.get('retval'), str) and callee['retval'].startswith('<Exception'):
            event_color = Fore.RED
        else:
            event_color = Fore.CYAN
            
        text = f"{prefix}{event_color}{event.upper().ljust(7)}{Style.RESET_ALL}"

        if caller:
            short_path = tracer._shorten_path(caller['path'])
            text += f" ({short_path} {Fore.YELLOW}line {caller['line']}{Style.RESET_ALL})"
            text += f" {Fore.GREEN}{caller['name']}{Style.RESET_ALL}"
        else:
            text += " (none)"

        arrow = '=>' if event == 'call' else '<='
        text += f" {arrow} "

        short_path = tracer._shorten_path(callee['path'])
        text += f" ({short_path} {Fore.YELLOW}line {callee['line']}{Style.RESET_ALL})"
        text += f" {Fore.GREEN}{callee['name']}{Style.RESET_ALL}"

        if is_parent_call:
            text += f" {Fore.MAGENTA}[parent method]{Style.RESET_ALL}"

        if tracer.is_show_args and event == 'call':
            for arg_name, value in callee['args'].items():
                if arg_name in ('self', 'cls') or isinstance(value, type):
                    continue
                text += '\n'
                text += f"{prefix_empty}{Fore.MAGENTA}{arg_name}{Style.RESET_ALL} = {_shorten_value(value)}"
                
        if tracer.is_show_args and event == 'return' and 'retval' in callee and callee['retval'] is not None:
            text += '\n'
            if isinstance(callee['retval'], str) and callee['retval'].startswith('<Exception'):
                text += f"{prefix_empty}{Fore.RED}retval{Style.RESET_ALL} = {Fore.RED}{_shorten_value(callee['retval'])}{Style.RESET_ALL}"
            else:
                text += f"{prefix_empty}{Fore.MAGENTA}retval{Style.RESET_ALL} = {_shorten_value(callee['retval'])}"
        print(text, flush=True)

    @staticmethod
    def _shorten_path(path):
        for path_cut in tracer.path_cuts:
            parts = path.split(path_cut)[1:]
            if parts:
                path = ''.join(parts)
        return path

    @staticmethod
    def _print():
        print('STEP DEPTH')
        step_prev = -1
        for record in tracer.history:
            if record[0] != step_prev + 1:
                print('...'.rjust(4))
            tracer._print_event(*record)
            step_prev = record[0]

    # ---------- 代理包装器 (三种粒度) ----------
    
    @classmethod
    def proxy_function(cls, func):
        """1. 代理单个独立的函数"""
        if not callable(func) or inspect.isclass(func):
            return func
            
        func_info = _get_func_info(func)

        @functools.wraps(func)
        def func_proxy(*args, _func=func, _info=func_info, **kwargs):
            prev_pause = tracer._pause_recording
            tracer._pause_recording = True
            callee_name = _func.__name__
            args_dict = _extract_args(_func, *args, **kwargs)

            ret_val = "<Exception raised>"
            try:
                tracer._manual_call(callee_name, _info['path'], _info['line'], args_dict)
                tracer._pause_recording = prev_pause
                ret_val = _func(*args, **kwargs)
                return ret_val
            except BaseException as e:
                ret_val = f"<Exception: {type(e).__name__}>"
                raise
            finally:
                tracer._pause_recording = True
                tracer._manual_return(ret_val, callee_name, _info['path'], _info['line'])
                tracer._pause_recording = prev_pause

        return func_proxy

    @classmethod
    def proxy_class(cls, target_cls):
        """2. 代理单个类中的所有方法"""
        for name, attr in target_cls.__dict__.items():
            if not callable(attr):
                continue

            if isinstance(attr, staticmethod):
                func = attr.__func__
                func_info = _get_func_info(func)

                @functools.wraps(func)
                def static_proxy(*args, _func=func, _name=name, _info=func_info, **kwargs):
                    prev_pause = tracer._pause_recording
                    tracer._pause_recording = True
                    callee_name = f"{target_cls.__name__}.{_name}"
                    args_dict = _extract_args(_func, *args, **kwargs)

                    ret_val = "<Exception raised>"
                    try:
                        tracer._manual_call(callee_name, _info['path'], _info['line'], args_dict)
                        tracer._pause_recording = prev_pause
                        ret_val = _func(*args, **kwargs)
                        return ret_val
                    except BaseException as e:
                        ret_val = f"<Exception: {type(e).__name__}>"
                        raise
                    finally:
                        tracer._pause_recording = True
                        tracer._manual_return(ret_val, callee_name, _info['path'], _info['line'])
                        tracer._pause_recording = prev_pause
                setattr(target_cls, name, staticmethod(static_proxy))

            elif isinstance(attr, classmethod):
                func = attr.__func__
                func_info = _get_func_info(func)

                @functools.wraps(func)
                def class_proxy(cls_arg, *args, _func=func, _name=name, _info=func_info, **kwargs):
                    prev_pause = tracer._pause_recording
                    tracer._pause_recording = True
                    callee_name = f"{cls_arg.__name__}.{_name}" if hasattr(cls_arg, '__name__') else f"{target_cls.__name__}.{_name}"
                    args_dict = _extract_args(_func, cls_arg, *args, **kwargs)
                    args_dict.setdefault('cls', cls_arg)
                    
                    ret_val = "<Exception raised>"
                    try:
                        tracer._manual_call(callee_name, _info['path'], _info['line'], args_dict)
                        tracer._pause_recording = prev_pause
                        ret_val = _func(cls_arg, *args, **kwargs)
                        return ret_val
                    except BaseException as e:
                        ret_val = f"<Exception: {type(e).__name__}>"
                        raise
                    finally:
                        tracer._pause_recording = True
                        tracer._manual_return(ret_val, callee_name, _info['path'], _info['line'])
                        tracer._pause_recording = prev_pause
                setattr(target_cls, name, classmethod(class_proxy))

            else:
                func = attr
                func_info = _get_func_info(func)

                @functools.wraps(func)
                def instance_proxy(self, *args, _func=func, _name=name, _info=func_info, **kwargs):
                    prev_pause = tracer._pause_recording
                    tracer._pause_recording = True
                    callee_name = f"{type(self).__name__}.{_name}"
                    args_dict = _extract_args(_func, self, *args, **kwargs)
                    args_dict.setdefault('self', self)
                    
                    ret_val = "<Exception raised>"
                    try:
                        tracer._manual_call(callee_name, _info['path'], _info['line'], args_dict)
                        tracer._pause_recording = prev_pause
                        ret_val = _func(self, *args, **kwargs)
                        return ret_val
                    except BaseException as e:
                        ret_val = f"<Exception: {type(e).__name__}>"
                        raise
                    finally:
                        tracer._pause_recording = True
                        tracer._manual_return(ret_val, callee_name, _info['path'], _info['line'])
                        tracer._pause_recording = prev_pause
                setattr(target_cls, name, instance_proxy)

        return target_cls

    @classmethod
    def proxy_module(cls, target_module):
        """3. 代理整个模块内（仅限该模块内定义）的所有类和函数"""
        for name, obj in inspect.getmembers(target_module):
            # 仅代理在该模块本身定义的对象，防止代理 import 进来的外部函数/类
            if getattr(obj, '__module__', None) != target_module.__name__:
                continue
            
            if inspect.isclass(obj):
                cls.proxy_class(obj)
            elif inspect.isfunction(obj):
                setattr(target_module, name, cls.proxy_function(obj))
                
        return target_module