import operator
import sys
from typing import Any

from parser import OpsItem, translate_source


class RuntimeError_(Exception):
    """Ошибка времени исполнения."""
    def __init__(self, msg: str, ip: int = -1, line: int = 0, col: int = 0):
        self.ip   = ip
        self.line = line
        self.col  = col
        loc = f"строка {line}, столбец {col}" if line else f"ip={ip}"
        super().__init__(f"RuntimeError ({loc}): {msg}")


# ── Обёртка для ссылки на переменную ─────────────────────────────────────────
# Отделяет имена переменных (VAR) от строковых значений (STR) на стеке.

class _VarRef:
    """Ссылка на переменную: хранит имя, не значение."""
    __slots__ = ('name',)
    def __init__(self, name: str): self.name = name
    def __repr__(self): return f'VarRef({self.name!r})'


# ── Вспомогательные функции ───────────────────────────────────────────────────

def _to_num(v: Any) -> int | float:
    """Приводит значение к числу; строки не принимаются."""
    if isinstance(v, (int, float)):
        return v
    raise TypeError(f"ожидалось число, получено {v!r}")

def _truthy(v: Any) -> bool:
    if isinstance(v, str):
        return bool(v)          # пустая строка — ложь
    return bool(_to_num(v))

def _make_binop(fn):
    """Фабрика: арифметическая бинарная операция (только числа)."""
    def op(st, env, arrays, ip, _ops, _inp):
        b = _to_num(_resolve(st.pop(), env))
        a = _to_num(_resolve(st.pop(), env))
        st.append(fn(a, b))
    return op

def _op_add(st, env, arrays, ip, _ops, _inp):
    """Сложение чисел или конкатенация строк."""
    b = _resolve(st.pop(), env)
    a = _resolve(st.pop(), env)
    if isinstance(a, str) or isinstance(b, str):
        st.append(str(a) + str(b))
    else:
        st.append(_to_num(a) + _to_num(b))

def _make_relop(fn):
    """Фабрика: операция сравнения -> 1 или 0. Работает для чисел и строк."""
    def op(st, env, arrays, ip, _ops, _inp):
        b = _resolve(st.pop(), env)
        a = _resolve(st.pop(), env)
        if isinstance(a, str) or isinstance(b, str):
            st.append(1 if fn(str(a), str(b)) else 0)
        else:
            st.append(1 if fn(_to_num(a), _to_num(b)) else 0)
    return op

def _resolve(v: Any, env: dict) -> Any:
    """Разрешает _VarRef через env; всё остальное возвращает как есть."""
    if isinstance(v, _VarRef):
        if v.name not in env:
            raise NameError(f"переменная {v.name!r} не определена")
        return env[v.name]
    return v


# ── Обработчики операций ──────────────────────────────────────────────────────

def _op_assign(st, env, arrays, ip, ops, inp):
    ref = st.pop()            # VAR → _VarRef
    val = _resolve(st.pop(), env)
    env[ref.name] = val

def _op_input(st, env, arrays, ip, ops, inp):
    ref = st.pop()            # _VarRef
    raw = inp()
    try:
        env[ref.name] = int(raw)
    except ValueError:
        try:
            env[ref.name] = float(raw)
        except ValueError:
            env[ref.name] = raw   # строковый ввод

def _op_output(st, env, arrays, ip, ops, inp):
    val = _resolve(st.pop(), env)
    print(val)

def _op_arr_read(st, env, arrays, ip, ops, inp):
    i   = int(_resolve(st.pop(), env))
    ref = st.pop()            # _VarRef
    if ref.name not in arrays or i not in arrays[ref.name]:
        raise NameError(f"{ref.name}[{i}] не определено")
    st.append(arrays[ref.name][i])

def _op_arr_assign(st, env, arrays, ip, ops, inp):
    val = _resolve(st.pop(), env)
    i   = int(_resolve(st.pop(), env))
    ref = st.pop()            # _VarRef
    if ref.name not in arrays:
        arrays[ref.name] = {}
    arrays[ref.name][i] = val

def _op_input_arr(st, env, arrays, ip, ops, inp):
    i   = int(_resolve(st.pop(), env))
    ref = st.pop()            # _VarRef
    raw = inp()
    try:
        val = int(raw)
    except ValueError:
        try:
            val = float(raw)
        except ValueError:
            val = raw
    if ref.name not in arrays:
        arrays[ref.name] = {}
    arrays[ref.name][i] = val

def _op_jmp(st, env, arrays, ip, ops, inp):
    target = st.pop()
    return int(target)

def _op_jf(st, env, arrays, ip, ops, inp):
    target = st.pop()
    cond   = _resolve(st.pop(), env)
    if not _truthy(cond):
        return int(target)


_OPS: dict[str, Any] = {
    '+':      _op_add,
    '-':      _make_binop(operator.sub),
    '*':      _make_binop(operator.mul),
    '/':      _make_binop(operator.truediv),
    '<':      _make_relop(operator.lt),
    '>':      _make_relop(operator.gt),
    '<=':     _make_relop(operator.le),
    '>=':     _make_relop(operator.ge),
    '==':     _make_relop(operator.eq),
    '!=':     _make_relop(operator.ne),
    ':=':     _op_assign,
    'INPUT':  _op_input,
    'OUTPUT': _op_output,
    '[]':     _op_arr_read,
    '[]:=':   _op_arr_assign,
    'INPUT[]':_op_input_arr,
    'JMP':    _op_jmp,
    'JF':     _op_jf,
}


# ── Обработчики по kind ───────────────────────────────────────────────────────

def _kind_num(item, st, env, arrays, ip, ops, inp):
    st.append(item.value)

def _kind_var(item, st, env, arrays, ip, ops, inp):
    st.append(_VarRef(item.value))   # обёртка-ссылка, не само значение

def _kind_str(item, st, env, arrays, ip, ops, inp):
    st.append(item.value)            # строковое значение (plain str)

def _kind_label(item, st, env, arrays, ip, ops, inp):
    st.append(item.value)    # кладём адрес перехода

def _kind_op(item, st, env, arrays, ip, ops, inp):
    return _OPS[item.value](st, env, arrays, ip, ops, inp)

_KIND: dict[str, Any] = {
    'NUM':   _kind_num,
    'VAR':   _kind_var,
    'STR':   _kind_str,
    'LABEL': _kind_label,
    'OP':    _kind_op,
}


# ── Вычисление строки/столбца ────────────────────────────────────────────────

def _line_col(source: str, pos: int) -> tuple[int, int]:
    """(строка, столбец) для позиции pos, оба с единицы."""
    line = source[:pos].count('\n') + 1
    col  = pos - source.rfind('\n', 0, pos)
    return line, col


# ── Главный цикл ──────────────────────────────────────────────────────────────

def run(ops: list[OpsItem], inp=None,
        _env: dict | None = None, _arrays: dict | None = None,
        _source: str | None = None) -> dict:
    """Исполняет список ОПС-инструкций.

    inp     — функция без аргументов, возвращающая строку (по умолчанию input()).
    _env    — начальное окружение переменных (мутируется на месте).
    _arrays — начальное состояние массивов (мутируется).
    _source — исходный текст (для вывода номера строки при ошибке).
    Возвращает финальное окружение переменных.
    """
    if inp is None:
        inp = input

    stack:  list[Any]        = []
    env:    dict[str, Any]   = _env    if _env    is not None else {}
    arrays: dict[str, dict]  = _arrays if _arrays is not None else {}

    ip = 0
    n  = len(ops)
    while ip < n:
        item = ops[ip]
        try:
            result = _KIND[item.kind](item, stack, env, arrays, ip, ops, inp)
        except RuntimeError_:
            raise
        except Exception as e:
            if _source and item.pos is not None:
                line, col = _line_col(_source, item.pos)
                raise RuntimeError_(str(e), ip, line, col) from None
            raise RuntimeError_(str(e), ip) from None
        if result is not None:
            ip = result
        else:
            ip += 1

    return env


def run_source(source: str, inp=None, **kw) -> dict:
    """Разбирает исходный код и сразу исполняет."""
    return run(translate_source(source), inp=inp, _source=source, **kw)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        src = sys.stdin.read()
    else:
        with open(sys.argv[1], encoding='utf-8') as f:
            src = f.read()
    try:
        run_source(src)
    except Exception as e:
        print(e, file=sys.stderr)
        sys.exit(1)
