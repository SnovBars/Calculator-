import os
import sys
import math
import socket
import threading
import webbrowser
from datetime import datetime

from flask import Flask, render_template, request, session, jsonify


def resource_path(relative_path):
    """Возвращает путь к ресурсу: работает и при обычном запуске, и внутри .exe (PyInstaller)."""
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


app = Flask(
    __name__,
    template_folder=resource_path('templates'),
    static_folder=resource_path('templates/static'),
    static_url_path='/static',
)
app.config['SECRET_KEY'] = 'your-secret-key-here'

def convert_base(number, from_base, to_base):
    """
    Конвертирует число между системами счисления.
    Поддерживаются основания от 2 до 36.
    """
    try:
        # Проверяем, является ли число отрицательным
        negative = False
        if str(number).startswith('-'):
            negative = True
            number = str(number)[1:]
        
        if from_base != 10:
            num_decimal = int(str(number), from_base)
        else:
            num_decimal = int(number)
        
        if negative:
            num_decimal = -num_decimal
            
        if to_base == 10:
            return str(num_decimal)
            
        digits = '0123456789abcdefghijklmnopqrstuvwxyz'
        if num_decimal == 0:
            return '0'
            
        # Обрабатываем отрицательные числа
        if num_decimal < 0:
            negative = True
            num_decimal = abs(num_decimal)
        else:
            negative = False
            
        result = ''
        while num_decimal > 0:
            result = digits[num_decimal % to_base] + result
            num_decimal //= to_base
            
        if negative:
            result = '-' + result
            
        return result.upper()
    except ValueError:
        return "Ошибка: некорректный ввод для системы счисления"

def perform_operation(num1, base1, num2, base2, operation, result_base):
    """
    Выполняет арифметические операции с числами в разных системах счисления
    """
    try:
        # Конвертируем оба числа в десятичную систему
        if base1 != 10:
            n1 = int(str(num1), base1)
        else:
            n1 = int(num1)
            
        if base2 != 10:
            n2 = int(str(num2), base2)
        else:
            n2 = int(num2)
        
        # Выполняем операцию
        if operation == '+':
            result = n1 + n2
        elif operation == '-':
            result = n1 - n2
        elif operation == '*':
            result = n1 * n2
        elif operation == '/':
            if n2 == 0:
                return "Ошибка: деление на ноль"
            result = n1 / n2
        elif operation == '^':
            result = n1 ** n2
        else:
            return "Неизвестная операция"
        
        # Конвертируем результат в нужную систему счисления
        if result_base == 10:
            return str(result)
        else:
            return convert_base(str(int(result)), 10, result_base)
            
    except ValueError:
        return "Ошибка: некорректный ввод чисел"
    except Exception as e:
        return f"Ошибка: {str(e)}"

def convert_memory_units(value, from_unit, to_unit):
    """
    Конвертирует между единицами измерения памяти
    """
    units = {
        'bit': 1,
        'byte': 8,
        'kb': 8 * 1024,
        'mb': 8 * 1024 * 1024,
        'gb': 8 * 1024 * 1024 * 1024,
        'tb': 8 * 1024 * 1024 * 1024 * 1024
    }
    
    try:
        value_bits = float(value) * units[from_unit]
        result = value_bits / units[to_unit]
        return round(result, 6)
    except:
        return None

def calculate_screen_params(width, height, diagonal):
    """
    Вычисляет параметры экрана: соотношение сторон, PPI, площадь и т.д.
    """
    try:
        # Находим наибольший общий делитель для соотношения сторон
        def gcd(a, b):
            while b:
                a, b = b, a % b
            return a
        
        divisor = gcd(width, height)
        aspect_ratio = f"{width//divisor}:{height//divisor}"
        
        # Вычисляем PPI (пикселей на дюйм)
        ppi = math.sqrt(width**2 + height**2) / diagonal
        
        # Вычисляем площадь экрана
        width_cm = (diagonal * 2.54 * width) / math.sqrt(width**2 + height**2)
        height_cm = (diagonal * 2.54 * height) / math.sqrt(width**2 + height**2)
        area = width_cm * height_cm
        
        # Вычисляем плотность пикселей
        pixel_density = (width * height) / area if area > 0 else 0
        
        return {
            'aspect_ratio': aspect_ratio,
            'ppi': round(ppi, 2),
            'width_cm': round(width_cm, 2),
            'height_cm': round(height_cm, 2),
            'area': round(area, 2),
            'pixel_density': round(pixel_density, 2)
        }
    except:
        return None

def calculate_image_memory(width, height, color_depth, compression=1.0):
    """
    Вычисляет объем памяти для изображения
    """
    try:
        # Общее количество пикселей
        total_pixels = width * height
        
        # Объем памяти в битах
        memory_bits = total_pixels * color_depth
        
        # Объем памяти в байтах
        memory_bytes = memory_bits / 8
        
        # Объем памяти с учетом коэффициента сжатия
        memory_compressed = memory_bytes * compression
        
        # Преобразуем в удобные единицы измерения
        units = ["Б", "КБ", "МБ", "ГБ"]
        memory_value = memory_compressed
        unit_index = 0
        
        while memory_value >= 1024 and unit_index < len(units) - 1:
            memory_value /= 1024
            unit_index += 1
            
        return {
            'total_pixels': total_pixels,
            'memory_bits': memory_bits,
            'memory_bytes': memory_bytes,
            'memory_compressed': memory_compressed,
            'memory_display': round(memory_value, 2),
            'memory_unit': units[unit_index]
        }
    except:
        return None

def calculate_resolution_from_memory(memory, color_depth, aspect_ratio, compression=1.0):
    """
    Вычисляет разрешение на основе объема памяти и других параметров
    """
    try:
        # Преобразуем память в байты
        memory_bytes = memory
        if memory_bytes <= 0:
            return None
            
        # Вычисляем общее количество пикселей
        total_pixels = (memory_bytes * 8 * compression) / color_depth
        
        # Вычисляем ширину и высоту на основе соотношения сторон
        ratio_parts = aspect_ratio.split(':')
        if len(ratio_parts) != 2:
            return None
            
        ratio_width = float(ratio_parts[0])
        ratio_height = float(ratio_parts[1])
        
        height = math.sqrt(total_pixels * ratio_height / ratio_width)
        width = total_pixels / height
        
        return {
            'width': round(width),
            'height': round(height),
            'total_pixels': round(total_pixels)
        }
    except:
        return None

def add_to_history(operation_type, input_data, result):
    """
    Добавляет запись в историю вычислений
    """
    if 'history' not in session:
        session['history'] = []
    
    history_entry = {
        'type': operation_type,
        'input': input_data,
        'result': result,
        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Добавляем в начало списка (новые сверху)
    session['history'].insert(0, history_entry)
    
    # Ограничиваем историю последними 20 записями
    if len(session['history']) > 20:
        session['history'] = session['history'][:20]
    
    # Помечаем сессию как измененную
    session.modified = True

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        context = process_form(request)
        context['formulas'] = FORMULAS
        context['history'] = session.get('history', [])
        return render_template('index.html', **context)

    return render_template(
        'index.html',
        result='', error='', screen_result=None, image_result=None,
        resolution_result=None, memory_result=None, operation_result=None,
        formulas=FORMULAS,
        history=session.get('history', []),
        last_expression='',
        last_number='',
        last_from_base='10',
        last_to_base='16',
        last_memory_value='',
        last_from_unit='byte',
        last_to_unit='mb',
        last_screen_width='',
        last_screen_height='',
        last_screen_diagonal='',
        last_image_width='',
        last_image_height='',
        last_color_depth='24',
        last_compression='1.0',
        last_res_memory='',
        last_res_memory_unit='МБ',
        last_res_color_depth='24',
        last_res_aspect_ratio='16:9',
        last_res_compression='1.0',
        last_operation_num1='',
        last_operation_base1='2',
        last_operation='+',
        last_operation_num2='',
        last_operation_base2='2',
        last_operation_result_base='10'
    )


FORMULAS = [
    {"name": "Объем памяти изображения", "formula": "Ширина × Высота × Глубина_цвета / 8"},
    {"name": "Размер несжатого видео", "formula": "Ширина × Высота × Глубина_цвета × Частота_кадров × Длительность / 8"},
    {"name": "Информационный объем текста", "formula": "Количество_символов × Размер_символа_в_битах / 8"},
    {"name": "Скорость передачи данных", "formula": "Размер_данных / Время"},
    {"name": "Количество цветов в палитре", "formula": "2^Глубина_цвета"},
    {"name": "Пикселей на дюйм (PPI)", "formula": "√(Ширина² + Высота²) / Диагональ"},
    {"name": "Время передачи файла", "formula": "Размер_файла / Скорость_передачи"},
    {"name": "Коэффициент компрессии", "formula": "Размер_исходного / Размер_сжатого"},
]


def process_form(request):
    """Обрабатывает POST-форму, возвращает словарь контекста для шаблона.

    Заполняет session['...'] значениями для автозаполнения и
    session['history'] записями истории (максимум 20, включая частицы).
    """
    result = ''
    error = ''
    screen_result = None
    image_result = None
    resolution_result = None
    memory_result = None
    operation_result = None

    # Инициализируем историю, если её нет
    if 'history' not in session:
        session['history'] = []

    try:
        # Основные арифметические операции
        if 'expression' in request.form:
            expression = request.form['expression']
            allowed_chars = set('0123456789+-*/().^ ')
            if not all(char in allowed_chars for char in expression):
                error = "Недопустимые символы в выражении"
            else:
                # Сохраняем выражение в сессии
                session['last_expression'] = expression

                result = str(eval(expression.replace('^', '**')))

                # Добавляем в историю
                add_to_history('calculation', expression, result)

        # Арифметические операции с разными системами счисления
        elif 'operation_num1' in request.form:
            num1 = request.form['operation_num1']
            base1 = int(request.form['operation_base1'])
            operation = request.form['operation']
            num2 = request.form['operation_num2']
            base2 = int(request.form['operation_base2'])
            result_base = int(request.form['operation_result_base'])

            # Сохраняем значения в сессии
            session['last_operation_num1'] = num1
            session['last_operation_base1'] = base1
            session['last_operation'] = operation
            session['last_operation_num2'] = num2
            session['last_operation_base2'] = base2
            session['last_operation_result_base'] = result_base

            operation_result = perform_operation(num1, base1, num2, base2, operation, result_base)

            # Добавляем в историю
            base_names = {2: 'двоичной', 8: 'восьмеричной', 10: 'десятичной', 16: 'шестнадцатеричной'}
            operation_symbols = {'+': 'плюс', '-': 'минус', '*': 'умножить на', '/': 'разделить на', '^': 'в степени'}

            input_desc = f"{num1} ({base_names.get(base1, f'основание {base1}')}) {operation_symbols.get(operation, operation)} {num2} ({base_names.get(base2, f'основание {base2}')}) → основание {result_base}"
            add_to_history('system_operation', input_desc, operation_result)

        # Перевод систем счисления
        elif 'number' in request.form and 'from_base' in request.form:
            number = request.form['number']
            from_base = int(request.form['from_base'])
            to_base = int(request.form['to_base'])

            # Сохраняем значения в сессии
            session['last_number'] = number
            session['last_from_base'] = from_base
            session['last_to_base'] = to_base

            result = convert_base(number, from_base, to_base)

            # Добавляем в историю
            add_to_history('conversion',
                          f"{number} из {from_base} в {to_base}",
                          result)

        # Перевод единиц памяти
        elif 'memory_value' in request.form:
            value = float(request.form['memory_value'])
            from_unit = request.form['from_unit']
            to_unit = request.form['to_unit']

            # Сохраняем значения в сессии
            session['last_memory_value'] = value
            session['last_from_unit'] = from_unit
            session['last_to_unit'] = to_unit

            memory_result = convert_memory_units(value, from_unit, to_unit)
            if memory_result is None:
                error = "Ошибка конвертации единиц памяти"
            else:
                # Добавляем в историю
                add_to_history('memory_conversion',
                              f"{value} {from_unit} → {to_unit}",
                              memory_result)

        # Расчет параметров экрана
        elif 'screen_width' in request.form:
            width = int(request.form['screen_width'])
            height = int(request.form['screen_height'])
            diagonal = float(request.form['screen_diagonal'])

            # Сохраняем значения в сессии
            session['last_screen_width'] = width
            session['last_screen_height'] = height
            session['last_screen_diagonal'] = diagonal

            screen_result = calculate_screen_params(width, height, diagonal)
            if not screen_result:
                error = "Ошибка расчета параметров экрана"
            else:
                # Добавляем в историю
                add_to_history('screen_calculation',
                              f"Экран: {width}x{height}, {diagonal}\"",
                              f"Соотношение: {screen_result['aspect_ratio']}, PPI: {screen_result['ppi']}")

        # Расчет объема памяти изображения
        elif 'image_width' in request.form:
            width = int(request.form['image_width'])
            height = int(request.form['image_height'])
            color_depth = int(request.form['color_depth'])
            compression = float(request.form.get('compression', 1.0))

            # Сохраняем значения в сессии
            session['last_image_width'] = width
            session['last_image_height'] = height
            session['last_color_depth'] = color_depth
            session['last_compression'] = compression

            image_result = calculate_image_memory(width, height, color_depth, compression)
            if not image_result:
                error = "Ошибка расчета объема памяти изображения"
            else:
                # Добавляем в историю
                add_to_history('image_calculation',
                              f"Изображение: {width}x{height}, {color_depth} бит",
                              f"{image_result['memory_display']} {image_result['memory_unit']}")

        # Расчет разрешения из объема памяти
        elif 'res_memory' in request.form:
            memory = float(request.form['res_memory'])
            memory_unit = request.form['res_memory_unit']
            color_depth = int(request.form['res_color_depth'])
            aspect_ratio = request.form['res_aspect_ratio']
            compression = float(request.form.get('res_compression', 1.0))

            # Сохраняем значения в сессии
            session['last_res_memory'] = memory
            session['last_res_memory_unit'] = memory_unit
            session['last_res_color_depth'] = color_depth
            session['last_res_aspect_ratio'] = aspect_ratio
            session['last_res_compression'] = compression

            # Конвертируем память в байты
            unit_multipliers = {
                "Б": 1,
                "КБ": 1024,
                "МБ": 1024 * 1024,
                "ГБ": 1024 * 1024 * 1024
            }

            memory_bytes = memory * unit_multipliers.get(memory_unit, 1)

            resolution_result = calculate_resolution_from_memory(
                memory_bytes, color_depth, aspect_ratio, compression
            )
            if not resolution_result:
                error = "Ошибка расчета разрешения"
            else:
                # Добавляем в историю
                add_to_history('resolution_calculation',
                              f"Память: {memory} {memory_unit}, {color_depth} бит, {aspect_ratio}",
                              f"{resolution_result['width']}x{resolution_result['height']}")

    except ZeroDivisionError:
        error = "Ошибка: деление на ноль"
    except Exception as e:
        error = f"Ошибка: {str(e)}"

    return {
        'result': result,
        'error': error,
        'screen_result': screen_result,
        'image_result': image_result,
        'resolution_result': resolution_result,
        'memory_result': memory_result,
        'operation_result': operation_result,
    }

@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    """JSON-API: расчёт без перезагрузки страницы (для всплывающих панелей)."""
    try:
        context = process_form(request)
        response = {
            'ok': not context['error'],
            'error': context['error'],
            'result': context['result'],
            'operation_result': context['operation_result'],
            'memory_result': context['memory_result'],
            'screen_result': context['screen_result'],
            'image_result': context['image_result'],
            'resolution_result': context['resolution_result'],
            'history': session.get('history', []),
        }
        return jsonify(response)
    except Exception as e:
        return jsonify({'ok': False, 'error': f'Ошибка: {str(e)}'}), 400


@app.route('/api/history', methods=['GET'])
def api_history():
    """Возвращает общую историю вычислений."""
    return jsonify({'history': session.get('history', [])})


@app.route('/clear_history', methods=['POST'])
def clear_history():
    """Очищает историю вычислений"""
    if 'history' in session:
        session['history'] = []
        session.modified = True
    return '', 204

def open_browser(url):
    """Открывает браузер после того, как сервер начал отвечать."""
    def _open():
        webbrowser.open(url)
    threading.Timer(0.5, _open).start()


def find_free_port(start_port=5000):
    """Возвращает указанный порт, если он свободен, иначе следующий свободный."""
    port = start_port
    while True:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('127.0.0.1', port))
                return port
            except OSError:
                port += 1


def create_tray_icon(url):
    """Создаёт иконку в системном трее с меню «Открыть» и «Выход»."""
    try:
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        return None

    # Рисуем иконку: синий квадрат с белыми символами «+-»
    image = Image.new('RGBA', (64, 64), (78, 115, 223, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle([8, 28, 56, 36], fill=(255, 255, 255, 255))
    draw.rectangle([28, 8, 36, 56], fill=(255, 255, 255, 255))

    def on_exit(icon, item):
        icon.stop()

    def on_open(icon, item):
        webbrowser.open(url)

    menu = pystray.Menu(
        pystray.MenuItem('Открыть в браузере', on_open, default=True),
        pystray.MenuItem('Выход', on_exit),
    )
    return pystray.Icon('calculator', image, 'Калькулятор', menu)


def main():
    from waitress import serve

    port = find_free_port()
    url = f'http://127.0.0.1:{port}'

    print('=' * 50)
    print('  Калькулятор запущен!')
    print(f'  Адрес: {url}')
    print('  Иконка доступна в системном трее (нижняя панель)')
    print('=' * 50)

    open_browser(url)

    # Запускаем сервер в фоновом потоке
    server_thread = threading.Thread(
        target=serve, kwargs={'app': app, 'host': '127.0.0.1', 'port': port, 'threads': 8},
        daemon=True
    )
    server_thread.start()

    # Запускаем трей-иконку в главном потоке
    tray = create_tray_icon(url)
    if tray is not None:
        try:
            tray.run()
        except Exception:
            # Если трей недоступен — ждём завершения серверного потока
            server_thread.join()
        # Выход из трея = закрытие приложения
        os._exit(0)
    else:
        print('Трей недоступен, сервер работает в фоне. Нажмите Ctrl+C для остановки...')
        try:
            server_thread.join()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()