'''
python -m pytest test_lexer.py -v
'''

import pytest
from lexer import Token, LexError, tokenize

# ── Вспомогательная функция ────────────────────────────────────────────────────

def types(src: str) -> list[str]:
    """Возвращает только типы лексем"""
    return [t.type for t in tokenize(src)]

def tv(src: str) -> list[tuple[str, str]]:
    """Возвращает пары (type, value)."""
    return [(t.type, t.value) for t in tokenize(src)]

# ── Пустой ввод и пробелы ──────────────────────────────────────────────────────

def test_empty():
    assert types('') == ['eof']

def test_only_spaces():
    assert types('   \t\n') == ['eof']

# ── Однозначные операторы (op1) ────────────────────────────────────────────────

@pytest.mark.parametrize('ch, typ', [
    ('+', 'plus'), ('-', 'minus'), ('*', 'mul'), ('/', 'div'),
    ('(', 'lparen'), (')', 'rparen'),
    ('[', 'lbracket'), (']', 'rbracket'),
    (';', 'semi'),
])
def test_op1(ch, typ):
    assert types(ch) == [typ, 'eof']

# ── Операторы сравнения ────────────────────────────────────────────────────────

@pytest.mark.parametrize('src, typ', [
    ('<',  'lt'),  ('<=', 'le'),
    ('>',  'gt'),  ('>=', 'ge'),
    ('=',  'assign'), ('==', 'eq'),
    ('!=', 'ne'),
])
def test_comparison(src, typ):
    assert types(src) == [typ, 'eof']

def test_lt_before_id():
    """< за которым сразу идентификатор — два отдельных токена."""
    assert types('<x') == ['lt', 'id', 'eof']

def test_gt_before_num():
    assert types('>1') == ['gt', 'num', 'eof']

def test_assign_before_id():
    """= за которым буква — присваивание, а не eq."""
    assert types('=x') == ['assign', 'id', 'eof']

# ── Числа ──────────────────────────────────────────────────────────────────────

def test_integer():
    assert tv('42') == [('num', '42'), ('eof', '')]

def test_float():
    assert tv('3.14') == [('num', '3.14'), ('eof', '')]

def test_integer_followed_by_op():
    assert types('2+3') == ['num', 'plus', 'num', 'eof']

def test_float_followed_by_semi():
    assert types('1.5;') == ['num', 'semi', 'eof']

def test_integer_followed_by_id():
    """Число сразу за буквой — разные токены."""
    assert types('2x') == ['num', 'id', 'eof']

# ── Идентификаторы ─────────────────────────────────────────────────────────────

def test_simple_id():
    assert tv('abc') == [('id', 'abc'), ('eof', '')]

def test_id_with_digits():
    assert tv('x1y2') == [('id', 'x1y2'), ('eof', '')]

def test_id_with_underscore():
    assert tv('my_var') == [('id', 'my_var'), ('eof', '')]

def test_id_uppercase():
    assert tv('Arr') == [('id', 'Arr'), ('eof', '')]

# ── Ключевые слова ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize('kw', ['if', 'then', 'else', 'end', 'while', 'do', 'input', 'output'])
def test_keyword(kw):
    assert types(kw) == [f'kw_{kw}', 'eof']

def test_keyword_prefix_is_id():
    """'iff' — не ключевое слово."""
    assert tv('iff') == [('id', 'iff'), ('eof', '')]

def test_keyword_in_expression():
    assert types('if(x)') == ['kw_if', 'lparen', 'id', 'rparen', 'eof']

# ── Позиции токенов ────────────────────────────────────────────────────────────

def test_positions():
    toks = tokenize('x = 1')
    assert toks[0].pos == 0   # x
    assert toks[1].pos == 2   # =
    assert toks[2].pos == 4   # 1

def test_position_after_spaces():
    toks = tokenize('   abc')
    assert toks[0].pos == 3

# ── Комплексные выражения ──────────────────────────────────────────────────────

def test_assign_expr():
    assert types('x = a + b * 2;') == [
        'id', 'assign', 'id', 'plus', 'id', 'mul', 'num', 'semi', 'eof',
    ]

def test_if_stmt():
    assert types('if (x < 10) then') == [
        'kw_if', 'lparen', 'id', 'lt', 'num', 'rparen', 'kw_then', 'eof',
    ]

def test_while_stmt():
    assert types('while (i <= n) do') == [
        'kw_while', 'lparen', 'id', 'le', 'id', 'rparen', 'kw_do', 'eof',
    ]

def test_array_access():
    assert types('arr[i]') == ['id', 'lbracket', 'id', 'rbracket', 'eof']

def test_array_assign():
    assert types('arr[0] = 3.14;') == [
        'id', 'lbracket', 'num', 'rbracket', 'assign', 'num', 'semi', 'eof',
    ]

def test_multiline():
    src = 'x = 1;\ny = 2;'
    assert types(src) == [
        'id', 'assign', 'num', 'semi',
        'id', 'assign', 'num', 'semi',
        'eof',
    ]

# ── Ошибки ─────────────────────────────────────────────────────────────────────

def test_error_bare_dot():
    with pytest.raises(LexError) as exc:
        tokenize('.5')
    assert exc.value.pos == 0

def test_error_unknown_char():
    with pytest.raises(LexError) as exc:
        tokenize('x @ y')
    assert exc.value.pos == 2

def test_error_exclamation_without_eq():
    with pytest.raises(LexError) as exc:
        tokenize('!x')
    assert exc.value.pos == 1

def test_error_double_dot_in_float():
    with pytest.raises(LexError) as exc:
        tokenize('1.2.3')
    assert exc.value.pos == 3
