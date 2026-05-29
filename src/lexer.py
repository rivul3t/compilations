from dataclasses import dataclass
from typing import Optional

# ── Токен ──────────────────────────────────────────────────────────────────────

@dataclass
class Token:
    """Одна лексема входного потока."""
    type: str    # имя лексемы: id, num, plus, kw_if, eof, ...
    value: str   # исходный текст лексемы
    pos: int     # позиция первого символа в исходном тексте

    def __repr__(self) -> str:
        return f"Token({self.type!r}, {self.value!r}, pos={self.pos})"


class LexError(Exception):
    """Ошибка лексического анализа."""
    def __init__(self, msg: str, pos: int, line: int = 0, col: int = 0):
        loc = f"строка {line}, столбец {col}" if line else f"pos {pos}"
        super().__init__(f"LexError ({loc}): {msg}")
        self.pos = pos
        self.line = line
        self.col = col


# ── Ключевые слова ─────────────────────────────────────────────────────────────

KEYWORDS: dict[str, str] = {
    'if':     'kw_if',
    'then':   'kw_then',
    'else':   'kw_else',
    'end':    'kw_end',
    'while':  'kw_while',
    'do':     'kw_do',
    'input':  'kw_input',
    'output': 'kw_output',
}

# Однозначные однобуквенные операторы (класс op1)
_OP1_TOKENS: dict[str, str] = {
    '+': 'plus', '-': 'minus', '*': 'mul', '/': 'div',
    '(': 'lparen', ')': 'rparen',
    '[': 'lbracket', ']': 'rbracket',
    ';': 'semi',
}

# ── Состояния автомата ──────────────────────────────────────────────────────────

START     = 'START'      # начальное (ожидание следующей лексемы)
IN_ID     = 'IN_ID'      # считывается идентификатор или ключевое слово
IN_INT    = 'IN_INT'     # считывается целая часть числа
IN_FLOAT  = 'IN_FLOAT'   # считывается дробная часть числа
IN_STR    = 'IN_STR'     # считывается строковый литерал (между кавычками)
AFTER_LT  = 'AFTER_LT'  # считан <, ожидается возможный =
AFTER_GT  = 'AFTER_GT'  # считан >, ожидается возможный =
AFTER_EQ  = 'AFTER_EQ'  # считан =, ожидается возможный =
AFTER_NOT = 'AFTER_NOT' # считан !, ожидается обязательный =
ERR       = 'ERR'        # ошибочное состояние

# ── Классификация входных символов ─────────────────────────────────────────────

_CHAR_CLASS: dict[str, str] = {
    **{c: 'L'   for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_'},
    **{c: 'D'   for c in '0123456789'},
    **{c: 'op1' for c in '+-*/()[];'},
    **{c: 'SP'  for c in ' \t\n\r'},
    '.': '.', '<': '<', '>': '>', '=': '=', '!': '!', '$': '$', '"': 'DQ',
}

def _char_class(ch: str) -> str:
    return _CHAR_CLASS.get(ch, '?')

# ── Таблица переходов ─────────────────────────────────────────────────────────
# Структура: { состояние: { класс_символа: (следующее_состояние, putback) } }
# putback=True  — символ возвращается в поток (↺), не включается в текущий буфер
# putback=False — символ потребляется и добавляется в буфер

_BACK = True   # алиас для удобства чтения

TRANSITIONS: dict[str, dict[str, tuple[str, bool]]] = {
    START: {
        'L':   (IN_ID,     False),
        'D':   (IN_INT,    False),
        '.':   (ERR,       False),
        'op1': (START,     False),
        '<':   (AFTER_LT,  False),
        '>':   (AFTER_GT,  False),
        '=':   (AFTER_EQ,  False),
        '!':   (AFTER_NOT, False),
        'SP':  (START,     False),
        '$':   (START,     False),
        'DQ':  (IN_STR,    False),   # начало строкового литерала
        '?':   (ERR,       False),
    },
    IN_ID: {
        'L':   (IN_ID,  False),
        'D':   (IN_ID,  False),
        '.':   (START,  _BACK),
        'op1': (START,  _BACK),
        '<':   (START,  _BACK),
        '>':   (START,  _BACK),
        '=':   (START,  _BACK),
        '!':   (START,  _BACK),
        'SP':  (START,  _BACK),
        '$':   (START,  _BACK),
        'DQ':  (START,  _BACK),
        '?':   (START,  _BACK),
    },
    IN_INT: {
        'L':   (START,    _BACK),
        'D':   (IN_INT,   False),
        '.':   (IN_FLOAT, False),
        'op1': (START,    _BACK),
        '<':   (START,    _BACK),
        '>':   (START,    _BACK),
        '=':   (START,    _BACK),
        '!':   (START,    _BACK),
        'SP':  (START,    _BACK),
        '$':   (START,    _BACK),
        'DQ':  (START,    _BACK),
        '?':   (START,    _BACK),
    },
    IN_FLOAT: {
        'L':   (START,    _BACK),
        'D':   (IN_FLOAT, False),
        '.':   (ERR,      False),
        'op1': (START,    _BACK),
        '<':   (START,    _BACK),
        '>':   (START,    _BACK),
        '=':   (START,    _BACK),
        '!':   (START,    _BACK),
        'SP':  (START,    _BACK),
        '$':   (START,    _BACK),
        'DQ':  (START,    _BACK),
        '?':   (START,    _BACK),
    },
    IN_STR: {
        # Внутри строки допускается всё, кроме закрывающей кавычки и EOF
        'L':   (IN_STR, False),
        'D':   (IN_STR, False),
        '.':   (IN_STR, False),
        'op1': (IN_STR, False),
        '<':   (IN_STR, False),
        '>':   (IN_STR, False),
        '=':   (IN_STR, False),
        '!':   (IN_STR, False),
        'SP':  (IN_STR, False),
        'DQ':  (START,  False),   # закрывающая кавычка — выдаём str
        '$':   (ERR,    False),   # незакрытая строка
        '?':   (IN_STR, False),   # прочие символы разрешены внутри строки
    },
    AFTER_LT: {
        'L':   (START, _BACK),
        'D':   (START, _BACK),
        '.':   (START, _BACK),
        'op1': (START, _BACK),
        '<':   (START, _BACK),
        '>':   (START, _BACK),
        '=':   (START, False),   # потребляем =, выдаём le
        '!':   (START, _BACK),
        'SP':  (START, _BACK),
        '$':   (START, _BACK),
        'DQ':  (START, _BACK),
        '?':   (START, _BACK),
    },
    AFTER_GT: {
        'L':   (START, _BACK),
        'D':   (START, _BACK),
        '.':   (START, _BACK),
        'op1': (START, _BACK),
        '<':   (START, _BACK),
        '>':   (START, _BACK),
        '=':   (START, False),   # потребляем =, выдаём ge
        '!':   (START, _BACK),
        'SP':  (START, _BACK),
        '$':   (START, _BACK),
        'DQ':  (START, _BACK),
        '?':   (START, _BACK),
    },
    AFTER_EQ: {
        'L':   (START, _BACK),
        'D':   (START, _BACK),
        '.':   (START, _BACK),
        'op1': (START, _BACK),
        '<':   (START, _BACK),
        '>':   (START, _BACK),
        '=':   (START, False),   # потребляем =, выдаём eq
        '!':   (START, _BACK),
        'SP':  (START, _BACK),
        '$':   (START, _BACK),
        'DQ':  (START, _BACK),
        '?':   (START, _BACK),
    },
    AFTER_NOT: {
        'L':   (ERR,   False),
        'D':   (ERR,   False),
        '.':   (ERR,   False),
        'op1': (ERR,   False),
        '<':   (ERR,   False),
        '>':   (ERR,   False),
        '=':   (START, False),   # потребляем =, выдаём ne
        '!':   (ERR,   False),
        'SP':  (ERR,   False),
        '$':   (ERR,   False),
        'DQ':  (ERR,   False),
        '?':   (ERR,   False),
    },
}

# ── Формирование лексемы при возврате в START ──────────────────────────────────

# Буфер сравнительных операторов → тип лексемы
_BUF_TO_TYPE: dict[str, str] = {
    '<': 'lt',  '<=': 'le',
    '>': 'gt',  '>=': 'ge',
    '=': 'assign', '==': 'eq',
    '!=': 'ne',
}

# Состояние -> функция (buf) -> тип лексемы
_EMIT: dict[str, object] = {
    IN_ID:    lambda buf: KEYWORDS.get(buf, 'id'),
    IN_INT:   lambda _: 'num',
    IN_FLOAT: lambda _: 'num',
    IN_STR:   lambda _: 'str',   # строковый литерал (значение включает кавычки)
    AFTER_LT:  _BUF_TO_TYPE.__getitem__,
    AFTER_GT:  _BUF_TO_TYPE.__getitem__,
    AFTER_EQ:  _BUF_TO_TYPE.__getitem__,
    AFTER_NOT: _BUF_TO_TYPE.__getitem__,
}

def _make_token(from_state: str, buf: str, pos: int) -> Token:
    """Создаёт Token по накопленному буферу и состоянию, из которого вышли в START."""
    return Token(_EMIT[from_state](buf), buf, pos)

# ── Главная функция ────────────────────────────────────────────────────────────

def _line_col(source: str, pos: int) -> tuple[int, int]:
    """Возвращает (номер строки, столбец) для позиции pos, оба с единицы."""
    import bisect
    starts = [0] + [i + 1 for i, ch in enumerate(source) if ch == '\n']
    line = bisect.bisect_right(starts, pos) - 1
    return line + 1, pos - starts[line] + 1


def tokenize(source: str) -> list[Token]:
    """Разбивает строку source на список лексем.

    Завершает список токеном eof.
    Поднимает LexError при обнаружении недопустимого символа.
    """
    tokens: list[Token] = []
    n = len(source)
    i = 0
    state = START
    buf = ''
    tok_start = 0

    while True:
        ch = source[i] if i < n else '$'
        cls = _char_class(ch)
        next_state, putback = TRANSITIONS[state][cls]

        if next_state == ERR:
            line, col = _line_col(source, i)
            raise LexError(f"неожиданный символ {ch!r}", i, line, col)

        if state == START:
            if next_state == START:
                # Мгновенный переход внутри START: однобуквенный токен или пропуск
                if cls == 'op1':
                    tokens.append(Token(_OP1_TOKENS[ch], ch, i))
                elif cls == '$':
                    tokens.append(Token('eof', '', i))
                    break
                # cls == 'SP': пробельный символ — пропускаем
                i += 1
            else:
                # Начинаем накапливать новую лексему
                buf = ch
                tok_start = i
                state = next_state
                i += 1
        else:
            if next_state == START:
                if not putback:
                    buf += ch      # потребляем текущий символ
                token = _make_token(state, buf, tok_start)
                tokens.append(token)
                buf = ''
                state = START
                if not putback:
                    i += 1
                # putback=True: i не меняем, перечитываем тот же символ
            else:
                buf += ch
                state = next_state
                i += 1

    return tokens

if __name__ == '__main__':
    import sys
    src = sys.stdin.read() if len(sys.argv) < 2 else sys.argv[1]
    for tok in tokenize(src):
        print(tok)
