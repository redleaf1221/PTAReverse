import functools
import re
import sys
import os
import inspect

MAX_SEQ_LEN = 20

def safe_repr(obj):
    """安全地返回对象的简短表示，对长序列进行截断"""
    try:
        if hasattr(obj, 'tolist'):
            lst = obj.tolist()
            if len(lst) > MAX_SEQ_LEN:
                return (f"{type(obj).__name__}([{', '.join(map(repr, lst[:3]))}, ..., "
                        f"{', '.join(map(repr, lst[-3:]))}], length={len(lst)})")
            return repr(obj)
    except Exception:
        pass
    if isinstance(obj, (list, tuple)):
        length = len(obj)
        if length > MAX_SEQ_LEN:
            head = ', '.join(map(repr, obj[:3]))
            tail = ', '.join(map(repr, obj[-3:]))
            return f"[{head}, ..., {tail}] (len={length})"
        return repr(obj)
    try:
        return repr(obj)
    except Exception:
        return f"<{type(obj).__name__} at {hex(id(obj))}>"

def proxy_class(cls=None, *, tracing_method=None, trace_filter=None):
    """
    装饰器工厂，用于代理类的所有方法/字段。
    参数:
        tracing_method : 正则，匹配的方法名将开启深度调用追踪
        trace_filter   : 正则，限制深度追踪只显示匹配的文件名（如 r'src/.*.py'）
    """
    if cls is None:
        return lambda cls_: proxy_class(cls_, tracing_method=tracing_method)

    if isinstance(tracing_method, str):
        tracing_pattern = re.compile(tracing_method)
    else:
        tracing_pattern = None

    def _make_trace_handler():
        depth = [0]
        def trace(frame, event, arg):
            code = getattr(frame, 'f_code', None)
            if code is None:
                return trace
            if event == 'call':
                if depth[0] <= 1:  # 只记录被追踪方法本身及其直接调用
                    indent = '  ' * depth[0]
                    # 提取参数并格式化
                    try:
                        args_info = inspect.getargvalues(frame)
                        # 构建位置参数列表
                        params = []
                        for name in args_info.args:
                            params.append(f"{name}={safe_repr(args_info.locals[name])}")
                        # 变长参数 *args
                        if args_info.varargs:
                            varargs_val = args_info.locals.get(args_info.varargs, ())
                            params.append(f"*{args_info.varargs}={safe_repr(varargs_val)}")
                        # 关键字参数 **kwargs
                        if args_info.keywords:
                            kwargs_val = args_info.locals.get(args_info.keywords, {})
                            params.append(f"**{args_info.keywords}={safe_repr(kwargs_val)}")
                        args_str = ', '.join(params)
                    except Exception:
                        args_str = "?"  # 若提取失败（如 Cython 帧）则显示 ?
                    print(f"{indent}→ {code.co_name}({args_str}) "
                        f"文件 {os.path.basename(code.co_filename)}:{frame.f_lineno}")
                depth[0] += 1
            elif event == 'return':
                depth[0] -= 1
                if depth[0] < 0:
                    depth[0] = 0
                if depth[0] <= 1:
                    indent = '  ' * depth[0]
                    print(f"{indent}← 返回 {safe_repr(arg)}")
            return trace
        return trace

    def _wrap_with_trace(method_proxy):
        @functools.wraps(method_proxy)
        def wrapper(self_or_cls, *args, **kwargs):
            trace_handler = _make_trace_handler()
            original_trace = sys.gettrace()
            sys.settrace(trace_handler)
            try:
                return method_proxy(self_or_cls, *args, **kwargs)
            finally:
                sys.settrace(original_trace)
        return wrapper

    for name, attr in cls.__dict__.items():
        if callable(attr):
            if isinstance(attr, staticmethod):
                func = attr.__func__
                @functools.wraps(func)
                def static_proxy(*args, _func=func, _name=name, **kwargs):
                    fmt_args = tuple(safe_repr(a) for a in args)
                    fmt_kwargs = {k: safe_repr(v) for k, v in kwargs.items()}
                    print(f"[{cls.__name__}.{_name}] 静态方法调用，args={fmt_args}, kwargs={fmt_kwargs}")
                    result = _func(*args, **kwargs)
                    print(f"[{cls.__name__}.{_name}] 返回值: {safe_repr(result)}")
                    return result
                setattr(cls, name, staticmethod(static_proxy))

            elif isinstance(attr, classmethod):
                func = attr.__func__
                @functools.wraps(func)
                def class_proxy(cls_arg, *args, _func=func, _name=name, **kwargs):
                    fmt_args = tuple(safe_repr(a) for a in args)
                    fmt_kwargs = {k: safe_repr(v) for k, v in kwargs.items()}
                    print(f"[{cls.__name__}.{_name}] 类方法调用(cls={safe_repr(cls_arg)}), args={fmt_args}, kwargs={fmt_kwargs}")
                    result = _func(cls_arg, *args, **kwargs)
                    print(f"[{cls.__name__}.{_name}] 返回值: {safe_repr(result)}")
                    return result
                setattr(cls, name, classmethod(class_proxy))

            else:  # 实例方法
                method = attr
                @functools.wraps(method)
                def instance_proxy(self, *args, _method=method, _name=name, **kwargs):
                    self_id = f"<{type(self).__name__} at {hex(id(self))}>"
                    fmt_args = tuple(safe_repr(a) for a in args)
                    fmt_kwargs = {k: safe_repr(v) for k, v in kwargs.items()}
                    print(f"[{cls.__name__}.{_name}] 实例方法调用(self={self_id}), "
                          f"args={fmt_args}, kwargs={fmt_kwargs}")
                    result = _method(self, *args, **kwargs)
                    print(f"[{cls.__name__}.{_name}] 返回值: {safe_repr(result)}")
                    return result

                if tracing_pattern and tracing_pattern.search(name):
                    wrapped_proxy = _wrap_with_trace(instance_proxy)
                    setattr(cls, name, wrapped_proxy)
                else:
                    setattr(cls, name, instance_proxy)

        else:  # 字段
            default_value = attr
            def make_getter(name):
                def getter(self):
                    value = self.__dict__.get(name, default_value)
                    print(f"[{cls.__name__}.{name}] 读取字段: {safe_repr(value)}")
                    return value
                return getter
            def make_setter(name):
                def setter(self, value):
                    print(f"[{cls.__name__}.{name}] 写入字段: {safe_repr(value)}")
                    self.__dict__[name] = value
                return setter
            setattr(cls, name, property(fget=make_getter(name), fset=make_setter(name)))

    return cls