from dataclasses import dataclass
from typing import Any

from lexer import Token, tokenize

# ── Ошибка синтаксиса ──────────────────────────────────────────────────────────

class ParseError(Exception):
    def __init__(self, msg: str, pos: int, line: int = 0, col: int = 0):
        self.msg  = msg
        self.pos  = pos
        self.line = line
        self.col  = col
        loc = f"строка {line}, столбец {col}" if line else f"позиция {pos}"
        super().__init__(f"ParseError ({loc}): {msg}")

# ── ОПС-элемент и контекст генерации ──────────────────────────────────────────

@dataclass
class OpsItem:
    kind: str           # 'NUM' | 'VAR' | 'STR' | 'LABEL' | 'OP'
    value: Any          # int/float | str
    pos: int | None = None   # позиция в исходном тексте (для сообщений об ошибках)

    def __repr__(self) -> str:
        return f"{self.kind}({self.value!r})"


class GenContext:
    def __init__(self):
        self.ops: list[OpsItem] = []
        self.last_tok: Token | None = None
        self.lhs_id: str = ''
        self.relop: str = ''
        self.label_stack: list[int] = []

    def emit(self, kind: str, value: Any) -> None:
        pos = self.last_tok.pos if self.last_tok else None
        self.ops.append(OpsItem(kind, value, pos))

    def placeholder(self) -> int:
        idx = len(self.ops)
        pos = self.last_tok.pos if self.last_tok else None
        self.ops.append(OpsItem('LABEL', None, pos))
        return idx

    def patch(self, idx: int) -> None:
        self.ops[idx].value = len(self.ops)

# ── Таблица LL(1)-разбора  ──────────────────────────────────────────────

_RELOPS      = frozenset({'lt', 'gt', 'le', 'ge', 'eq', 'ne'})
_EXPR_FOLLOW = frozenset({'semi', 'rparen', 'rbracket'}) | _RELOPS

PARSE_TABLE: dict[str, dict[str, int]] = {
    'Program': {
        'id': 1, 'kw_if': 2, 'kw_while': 3,
        'kw_input': 4, 'kw_output': 5, 'eof': 6,
    },
    'StmtList': {
        'id': 7, 'kw_if': 8, 'kw_while': 9, 'kw_input': 10, 'kw_output': 11,
        'kw_end': 12, 'kw_else': 12, 'eof': 12,
    },
    'AssignTail': {'assign': 13, 'lbracket': 14},
    'IfTail':     {'kw_end': 15, 'kw_else': 16},
    'ArrayOpt':   {'lbracket': 17, 'rparen': 18},
    'Cond':       {'lparen': 19, 'id': 20, 'num': 21, 'str': 48},
    'RelOp':      {'lt': 22, 'gt': 23, 'le': 24, 'ge': 25, 'eq': 26, 'ne': 27},
    'Expr':       {'lparen': 28, 'id': 29, 'num': 30, 'str': 47},
    'ExprTail':   {'plus': 31, 'minus': 32, **{k: 33 for k in _EXPR_FOLLOW}},
    'Term':       {'lparen': 34, 'id': 35, 'num': 36, 'str': 46},
    'TermTail':   {'mul': 37, 'div': 38, **{k: 39 for k in {'plus', 'minus'} | _EXPR_FOLLOW}},
    'Factor':     {'lparen': 40, 'id': 41, 'num': 42, 'str': 45},
    'FactorTail': {'lbracket': 43, **{k: 44 for k in {'mul', 'div', 'plus', 'minus'} | _EXPR_FOLLOW}},
}

# ── Правила грамматики ──────────────────────────────────────────────────────

RULES: dict[int, list[str]] = {
    1:  ['id', 'AssignTail', 'semi', 'StmtList'],
    2:  ['kw_if', 'lparen', 'Cond', 'rparen', 'kw_then', 'StmtList', 'IfTail', 'StmtList'],
    3:  ['kw_while', 'lparen', 'Cond', 'rparen', 'kw_do', 'StmtList', 'kw_end', 'StmtList'],
    4:  ['kw_input', 'lparen', 'id', 'ArrayOpt', 'rparen', 'semi', 'StmtList'],
    5:  ['kw_output', 'lparen', 'Expr', 'rparen', 'semi', 'StmtList'],
    6:  [],
    7:  ['id', 'AssignTail', 'semi', 'StmtList'],
    8:  ['kw_if', 'lparen', 'Cond', 'rparen', 'kw_then', 'StmtList', 'IfTail', 'StmtList'],
    9:  ['kw_while', 'lparen', 'Cond', 'rparen', 'kw_do', 'StmtList', 'kw_end', 'StmtList'],
    10: ['kw_input', 'lparen', 'id', 'ArrayOpt', 'rparen', 'semi', 'StmtList'],
    11: ['kw_output', 'lparen', 'Expr', 'rparen', 'semi', 'StmtList'],
    12: [],
    13: ['assign', 'Expr'],
    14: ['lbracket', 'Expr', 'rbracket', 'assign', 'Expr'],
    15: ['kw_end'],
    16: ['kw_else', 'StmtList', 'kw_end'],
    17: ['lbracket', 'Expr', 'rbracket'],
    18: [],
    19: ['lparen', 'Expr', 'rparen', 'TermTail', 'ExprTail', 'RelOp', 'Expr'],
    20: ['id', 'FactorTail', 'TermTail', 'ExprTail', 'RelOp', 'Expr'],
    21: ['num', 'TermTail', 'ExprTail', 'RelOp', 'Expr'],
    22: ['lt'],  23: ['gt'],  24: ['le'],  25: ['ge'],  26: ['eq'],  27: ['ne'],
    28: ['lparen', 'Expr', 'rparen', 'TermTail', 'ExprTail'],
    29: ['id', 'FactorTail', 'TermTail', 'ExprTail'],
    30: ['num', 'TermTail', 'ExprTail'],
    31: ['plus', 'Term', 'ExprTail'],
    32: ['minus', 'Term', 'ExprTail'],
    33: [],
    34: ['lparen', 'Expr', 'rparen', 'TermTail'],
    35: ['id', 'FactorTail', 'TermTail'],
    36: ['num', 'TermTail'],
    37: ['mul', 'Factor', 'TermTail'],
    38: ['div', 'Factor', 'TermTail'],
    39: [],
    40: ['lparen', 'Expr', 'rparen'],
    41: ['id', 'FactorTail'],
    42: ['num'],
    43: ['lbracket', 'Expr', 'rbracket'],
    44: [],
    # Строковые литералы
    45: ['str'],                                              # Factor → str
    46: ['str', 'TermTail'],                                  # Term   → str TermTail
    47: ['str', 'TermTail', 'ExprTail'],                      # Expr   → str TermTail ExprTail
    48: ['str', 'TermTail', 'ExprTail', 'RelOp', 'Expr'],     # Cond   → str TermTail ExprTail RelOp Expr
}

# ── Семантические действия ─────────────────────────────────────────────────────

_RELOP_SYM = {'lt': '<', 'gt': '>', 'le': '<=', 'ge': '>=', 'eq': '==', 'ne': '!='}

def _save_lhs(ctx):         ctx.lhs_id = ctx.last_tok.value
def _emit_var(ctx):         ctx.emit('VAR', ctx.last_tok.value)
def _emit_var_lhs(ctx):     ctx.emit('VAR', ctx.lhs_id)
def _save_relop(ctx):       ctx.relop = ctx.last_tok.type
def _emit_relop(ctx):       ctx.emit('OP', _RELOP_SYM[ctx.relop])
def _emit_arr_read(ctx):    ctx.emit('OP', '[]')
def _emit_arr_assign(ctx):  ctx.emit('OP', '[]:=')
def _emit_output(ctx):      ctx.emit('OP', 'OUTPUT')
def _emit_plus(ctx):        ctx.emit('OP', '+')
def _emit_minus(ctx):       ctx.emit('OP', '-')
def _emit_mul(ctx):         ctx.emit('OP', '*')
def _emit_div(ctx):         ctx.emit('OP', '/')

def _emit_num(ctx):
    v = ctx.last_tok.value
    ctx.emit('NUM', float(v) if '.' in v else int(v))

def _emit_str(ctx):
    # Значение токена — строка с кавычками, например '"hello"'; убираем их
    ctx.emit('STR', ctx.last_tok.value[1:-1])

def _emit_assign(ctx):
    ctx.emit('VAR', ctx.lhs_id)
    ctx.emit('OP', ':=')

def _emit_input_scalar(ctx):
    ctx.emit('VAR', ctx.lhs_id)
    ctx.emit('OP', 'INPUT')

def _emit_input_arr_op(ctx):
    ctx.emit('OP', 'INPUT[]')

'''
[условие]
L1_placeholder  JF      если false - прыгнуть на L1
[true-ветка A]
L2_placeholder  JMP
L1: [else-ветка B]
L2: [дальнейший код]
'''

def _if_after_cond(ctx):
    ctx.label_stack.append(ctx.placeholder())
    ctx.emit('OP', 'JF')

def _if_end(ctx):
    ctx.patch(ctx.label_stack.pop())

def _if_before_else(ctx):
    l1_idx = ctx.label_stack.pop()
    ctx.label_stack.append(ctx.placeholder())  # L2
    ctx.emit('OP', 'JMP')
    ctx.patch(l1_idx)                           # L1 = начало else-ветки

def _if_after_end(ctx):
    ctx.patch(ctx.label_stack.pop())

def _while_before_cond(ctx):
    ctx.label_stack.append(len(ctx.ops))        # L1 = начало условия

def _while_after_cond(ctx):
    ctx.label_stack.append(ctx.placeholder())   # L2 = после цикла
    ctx.emit('OP', 'JF')

def _while_end(ctx):
    l2_idx = ctx.label_stack.pop()
    l1_pos = ctx.label_stack.pop()
    ctx.emit('LABEL', l1_pos)
    ctx.emit('OP', 'JMP')
    ctx.patch(l2_idx)

# ── Таблица семантических действий (раздел 4.4) ────────────────────────────────
#
# SEMACT[n] — список из len(RULES[n])+1 элементов.
# Позиция i означает «сработать после i-го символа правила, перед (i+1)-м».
# Позиция 0 — перед первым символом; последняя позиция — после последнего.
# None (= _B) означает «пустое действие».
#
# Для правила с символами  [s0, s1, s2]
# слоты:  [a0, a1, a2, a3]
#          ↑   ↑   ↑   ↑
#         до  после после после
#         s0   s0   s1   s2

_B = None  # blank — пустое действие

SEMACT: dict[int, list] = {
    # Program / StmtList ── присваивание
    #          id           AssignTail   semi         StmtList
    1:  [_B,  _save_lhs,   _B,          _B,          _B         ],
    7:  [_B,  _save_lhs,   _B,          _B,          _B         ],

    # Program / StmtList ── if
    #          kw_if  (     Cond         )    kw_then       StmtList  IfTail  StmtList
    2:  [_B,  _B,    _B,  _B,           _B,  _if_after_cond, _B,      _B,    _B     ],
    8:  [_B,  _B,    _B,  _B,           _B,  _if_after_cond, _B,      _B,    _B     ],

    # Program / StmtList ── while
    #          kw_while  (                  Cond              )    kw_do              StmtList  kw_end       StmtList
    3:  [_B,  _B,       _while_before_cond, _B,              _B,  _while_after_cond, _B,       _while_end,  _B      ],
    9:  [_B,  _B,       _while_before_cond, _B,              _B,  _while_after_cond, _B,       _while_end,  _B      ],

    # Program / StmtList ── input
    #          kw_input  (    id           ArrayOpt  )    semi  StmtList
    4:  [_B,  _B,        _B,  _save_lhs,  _B,       _B,  _B,   _B      ],
    10: [_B,  _B,        _B,  _save_lhs,  _B,       _B,  _B,   _B      ],

    # Program / StmtList ── output
    #          kw_output  (    Expr  )              semi  StmtList
    5:  [_B,  _B,         _B,  _B,   _emit_output,  _B,   _B   ],
    11: [_B,  _B,         _B,  _B,   _emit_output,  _B,   _B   ],

    # AssignTail
    #           assign  Expr
    13: [_B,   _B,      _emit_assign   ],
    #           [               Expr  ]    assign  Expr
    14: [_emit_var_lhs, _B,  _B,  _B,  _B,  _emit_arr_assign],

    # IfTail
    #          kw_end
    15: [_B,  _if_end                ],
    #          kw_else          StmtList  kw_end
    16: [_B,  _if_before_else,  _B,       _if_after_end],

    # ArrayOpt
    #          [    Expr  ]
    17: [_emit_var_lhs, _B, _B, _emit_input_arr_op],
    #          ε
    18: [_emit_input_scalar],

    # Cond
    #          (    Expr  )    TermTail  ExprTail  RelOp  Expr
    19: [_B,  _B,  _B,  _B,  _B,       _B,       _B,    _emit_relop],
    #          id            FTail  TTail  ETail  RelOp  Expr
    20: [_B,  _emit_var,    _B,    _B,    _B,    _B,    _emit_relop],
    #          num           TTail  ETail  RelOp  Expr
    21: [_B,  _emit_num,    _B,    _B,    _B,    _emit_relop],

    # RelOp
    22: [_B, _save_relop], 23: [_B, _save_relop],
    24: [_B, _save_relop], 25: [_B, _save_relop],
    26: [_B, _save_relop], 27: [_B, _save_relop],

    # Expr
    #          id            FTail  TTail  ETail
    29: [_B,  _emit_var,    _B,    _B,    _B    ],
    #          num           TTail  ETail
    30: [_B,  _emit_num,    _B,    _B    ],

    # ExprTail
    #          plus  Term             ETail
    31: [_B,  _B,   _emit_plus,      _B  ],
    #          minus Term             ETail
    32: [_B,  _B,   _emit_minus,     _B  ],

    # Term
    #          id            FTail  TTail
    35: [_B,  _emit_var,    _B,    _B   ],
    #          num           TTail
    36: [_B,  _emit_num,    _B    ],

    # TermTail
    #          mul   Factor           TTail
    37: [_B,  _B,   _emit_mul,       _B  ],
    #          div   Factor           TTail
    38: [_B,  _B,   _emit_div,       _B  ],

    # Factor
    #          id            FTail
    41: [_B,  _emit_var,    _B   ],
    #          num
    42: [_B,  _emit_num         ],

    # FactorTail
    #          [    Expr  ]
    43: [_B,  _B,  _B,   _emit_arr_read],

    # Строковые литералы
    #          str
    45: [_B,  _emit_str],
    #          str           TermTail
    46: [_B,  _emit_str,    _B      ],
    #          str           TermTail  ExprTail
    47: [_B,  _emit_str,    _B,       _B       ],
    #          str           TermTail  ExprTail  RelOp  Expr
    48: [_B,  _emit_str,    _B,       _B,       _B,    _emit_relop],
}

# ── Обёртка для действий на стеке ─────────────────────────────────────────────

class _Sem:
    """Семантическое действие, которое может находиться на стеке разбора."""
    __slots__ = ('fn',)
    def __init__(self, fn): self.fn = fn

# ── Шаги разбора ──────────────────────────────────────────────────────────────

def _match(top, stack, tokens, pos, applied, ctx):
    tok = tokens[pos]
    if tok.type != top:
        raise ParseError(f"ожидался {top!r}, получен {tok.type!r} ({tok.value!r})", tok.pos)
    if ctx is not None:
        ctx.last_tok = tok
    stack.pop()
    return pos + 1

def _make_expand(rules_dict):
    """expand для режима без исполнения семантических действий."""
    def expand(top, stack, tokens, pos, applied, ctx):
        tok = tokens[pos]
        rule_num = PARSE_TABLE[top].get(tok.type)
        if rule_num is None:
            raise ParseError(
                f"нет правила для {top!r} при токене {tok.type!r} ({tok.value!r})", tok.pos
            )
        stack.pop()
        stack.extend(reversed(rules_dict[rule_num]))
        applied.append(rule_num)
        return pos
    return expand

def _expand_sem(top, stack, tokens, pos, applied, ctx):
    """expand для режима translate: вставляет _Sem-объекты между символами."""
    tok = tokens[pos]
    rule_num = PARSE_TABLE[top].get(tok.type)
    if rule_num is None:
        raise ParseError(
            f"нет правила для {top!r} при токене {tok.type!r} ({tok.value!r})", tok.pos
        )
    rule = RULES[rule_num]
    acts = SEMACT.get(rule_num, [None] * (len(rule) + 1))
    stack.pop()
    items: list = []
    if acts[0] is not None:
        items.append(_Sem(acts[0]))
    for i, sym in enumerate(rule):
        items.append(sym)
        if acts[i + 1] is not None:
            items.append(_Sem(acts[i + 1]))
    stack.extend(reversed(items))
    applied.append(rule_num)
    return pos

_TERMINALS = {
    'id', 'num', 'str',
    'plus', 'minus', 'mul', 'div',
    'assign', 'lparen', 'rparen', 'lbracket', 'rbracket', 'semi',
    'lt', 'gt', 'le', 'ge', 'eq', 'ne',
    'kw_if', 'kw_then', 'kw_else', 'kw_end', 'kw_while', 'kw_do',
    'kw_input', 'kw_output', 'eof',
}

_STEP_PARSE = {
    **{t:  _match               for t in _TERMINALS},
    **{nt: _make_expand(RULES)  for nt in PARSE_TABLE},
}

_STEP_TRANSLATE = {
    **{t:  _match       for t in _TERMINALS},
    **{nt: _expand_sem  for nt in PARSE_TABLE},
}

# ── Общий цикл разбора ─────────────────────────────────────────────────────────

def _run(tokens: list[Token], step: dict, ctx) -> list[int]:
    stack: list = ['eof', 'Program']
    pos = 0
    applied: list[int] = []
    while stack:
        top = stack[-1]
        if isinstance(top, _Sem):
            stack.pop()
            top.fn(ctx)
        else:
            pos = step[top](top, stack, tokens, pos, applied, ctx)
    return applied

# ── Публичные функции ──────────────────────────────────────────────────────────

def parse(tokens: list[Token]) -> list[int]:
    """Синтаксический разбор. Возвращает последовательность применённых правил."""
    return _run(tokens, _STEP_PARSE, ctx=None)

def translate(tokens: list[Token]) -> list[OpsItem]:
    """Разбор + генерация ОПС."""
    ctx = GenContext()
    _run(tokens, _STEP_TRANSLATE, ctx)
    return ctx.ops

def _line_col(source: str, pos: int) -> tuple[int, int]:
    """(строка, столбец) для позиции pos, оба с единицы."""
    line = source[:pos].count('\n') + 1
    col  = pos - source.rfind('\n', 0, pos)
    return line, col

def parse_source(source: str) -> list[int]:
    try:
        return parse(tokenize(source))
    except ParseError as e:
        if not e.line:
            line, col = _line_col(source, e.pos)
            raise ParseError(e.msg, e.pos, line, col) from None
        raise

def translate_source(source: str) -> list[OpsItem]:
    try:
        return translate(tokenize(source))
    except ParseError as e:
        if not e.line:
            line, col = _line_col(source, e.pos)
            raise ParseError(e.msg, e.pos, line, col) from None
        raise


if __name__ == '__main__':
    import sys
    src = sys.stdin.read() if len(sys.argv) < 2 else sys.argv[1]
    try:
        for i, item in enumerate(translate_source(src)):
            print(f'{i:3}: {item}')
    except Exception as e:
        print(e)
