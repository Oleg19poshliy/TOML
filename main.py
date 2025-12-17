import argparse
import sys
from typing import Dict, Any


class ConfigParser:
    def __init__(self):
        self.constants: Dict[str, Any] = {}
        self.pos = 0
        self.text = ""
        self.line = 1
        self.column = 1

    def error(self, message: str):
        raise Exception(f"Ошибка в строке {self.line}, столбец {self.column}: {message}")

    def skip_whitespace(self):
        while self.pos < len(self.text) and self.text[self.pos] in ' \t\r\n':
            if self.text[self.pos] == '\n':
                self.line += 1
                self.column = 0
            self.pos += 1
            self.column += 1

    def match(self, expected: str) -> bool:
        self.skip_whitespace()
        if self.text.startswith(expected, self.pos):
            self.pos += len(expected)
            self.column += len(expected)
            return True
        return False

    def expect(self, expected: str):
        if not self.match(expected):
            self.error(f"Ожидалось '{expected}'")

    def parse_number(self) -> int:
        self.skip_whitespace()
        start = self.pos

        # Знак
        if self.pos < len(self.text) and self.text[self.pos] in '+-':
            self.pos += 1
            self.column += 1

        # Цифры
        while self.pos < len(self.text) and self.text[self.pos].isdigit():
            self.pos += 1
            self.column += 1

        if start == self.pos:
            self.error("Ожидалось число")

        return int(self.text[start:self.pos])

    def parse_string(self) -> str:
        self.skip_whitespace()

        if not self.text.startswith('@"', self.pos):
            self.error('Ожидалась строка @"..."')

        self.pos += 2
        self.column += 2
        start = self.pos

        while self.pos < len(self.text) and not self.text.startswith('"', self.pos):
            if self.text[self.pos] == '\n':
                self.error('Незакрытая строка')
            self.pos += 1
            self.column += 1

        if self.pos >= len(self.text):
            self.error('Незакрытая строка')

        result = self.text[start:self.pos]
        self.pos += 1
        self.column += 1

        return result

    def parse_name(self) -> str:
        self.skip_whitespace()
        start = self.pos

        # Первый символ: _ или заглавная
        if self.pos < len(self.text) and (self.text[self.pos] == '_' or self.text[self.pos].isupper()):
            self.pos += 1
            self.column += 1
        else:
            self.error("Ожидалось имя (начинается с _ или заглавной буквы)")

        # Остальные символы: буквы, цифры, _
        while (self.pos < len(self.text) and
               (self.text[self.pos].isalnum() or self.text[self.pos] == '_')):
            self.pos += 1
            self.column += 1

        return self.text[start:self.pos]

    def parse_constant_expr(self) -> Any:
        """Парсит $(...) выражения"""
        self.expect('$(')
        self.skip_whitespace()

        # Определяем тип выражения
        if self.match('+'):
            a = self.parse_value()
            b = self.parse_value()
            self.expect(')')
            return a + b

        elif self.match('-'):
            a = self.parse_value()
            b = self.parse_value()
            self.expect(')')
            return a - b

        elif self.match('*'):
            a = self.parse_value()
            b = self.parse_value()
            self.expect(')')
            return a * b

        elif self.match('abs('):
            val = self.parse_value()
            self.expect(')')
            self.expect(')')
            return abs(val)

        elif self.match('mod('):
            a = self.parse_value()
            b = self.parse_value()
            self.expect(')')
            self.expect(')')
            return a % b

        else:
            # Просто константа $(CONST)
            name = self.parse_name()
            self.expect(')')
            if name not in self.constants:
                self.error(f"Неопределённая константа '{name}'")
            return self.constants[name]

    def parse_value(self) -> Any:
        self.skip_whitespace()

        if self.pos >= len(self.text):
            self.error("Неожиданный конец файла")

        # Число
        if self.text[self.pos].isdigit() or self.text[self.pos] in '+-':
            return self.parse_number()

        # Строка
        if self.text.startswith('@"', self.pos):
            return self.parse_string()

        # Константное выражение
        if self.text.startswith('$(', self.pos):
            return self.parse_constant_expr()

        # Словарь
        if self.text[self.pos] == '{':
            return self.parse_dict()

        # Имя константы (без $)
        name = self.parse_name()
        if name in self.constants:
            return self.constants[name]

        self.error(f"Неизвестное значение в позиции {self.pos}")

    def parse_dict(self) -> Dict[str, Any]:
        self.expect('{')
        result = {}

        while not self.match('}'):
            key = self.parse_name()
            self.expect(':')
            value = self.parse_value()
            result[key] = value

            if not self.match(','):
                self.skip_whitespace()
                if self.pos < len(self.text) and self.text[self.pos] != '}':
                    self.error("Ожидалось ',' или '}'")

        return result

    def parse(self, text: str) -> Dict[str, Any]:
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1
        self.constants = {}

        # Парсим константы
        while self.pos < len(self.text):
            self.skip_whitespace()

            if self.pos >= len(self.text):
                break

            # Пробуем распарсить константу
            try:
                saved_pos = self.pos
                saved_line = self.line
                saved_column = self.column

                name = self.parse_name()
                if self.match('<-'):
                    value = self.parse_value()
                    self.constants[name] = value
                    continue
                else:
                    # Не константа, откатываемся
                    self.pos = saved_pos
                    self.line = saved_line
                    self.column = saved_column
                    break

            except Exception:
                # Не константа, переходим к основному словарю
                break

        # Парсим основной словарь
        self.skip_whitespace()
        if self.pos >= len(self.text) or self.text[self.pos] != '{':
            # Если нет словаря, возвращаем пустой
            return {}

        return self.parse_dict()


def to_yaml(data: Dict[str, Any], indent: int = 0) -> str:
    lines = []
    prefix = '  ' * indent

    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(to_yaml(value, indent + 1))
        elif isinstance(value, str):
            lines.append(f'{prefix}{key}: "{value}"')
        else:
            lines.append(f"{prefix}{key}: {value}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Конвертер учебного конфигурационного языка в YAML (вариант 27)")
    parser.add_argument("-o", "--output", help="Путь к выходному файлу YAML")
    parser.add_argument("input_file", help="Путь к входному файлу")
    args = parser.parse_args()

    try:
        with open(args.input_file, 'r', encoding='utf-8') as f:
            input_text = f.read()

        config_parser = ConfigParser()
        result = config_parser.parse(input_text)
        yaml_output = to_yaml(result)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(yaml_output)
            print(f"Успешно создан {args.output}")
        else:
            print(yaml_output)

    except Exception as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
    print("Сделал Федькушев")