from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import csv
import os
import time


class DebugParser:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 15)
        self.csv_file = "debug_bets_data.csv"

    def debug_page_structure(self):
        """Анализ структуры страницы"""
        print("\n=== АНАЛИЗ СТРУКТУРЫ СТРАНИЦЫ ===")

        # 1. Проверяем текущий URL
        print(f"Текущий URL: {self.driver.current_url}")

        # 2. Ищем все элементы с классами содержащими ключевые слова
        keywords = ['bet', 'history', 'item', 'time', 'date', 'result', 'sum', 'factor']

        for keyword in keywords:
            elements = self.driver.find_elements(By.CSS_SELECTOR, f'[class*="{keyword}"]')
            if elements:
                print(f"\nЭлементы с '{keyword}': {len(elements)}")
                for i, elem in enumerate(elements[:3]):  # Показываем первые 3
                    try:
                        print(f"  {i + 1}. Классы: {elem.get_attribute('class')}")
                        print(f"     Текст: {elem.text[:100]}...")
                    except:
                        print(f"  {i + 1}. Не удалось прочитать элемент")

        # 3. Ищем конкретно кнопки разворачивания
        print("\n=== КНОПКИ РАЗВОРАЧИВАНИЯ ===")
        expanders = self.driver.find_elements(By.CSS_SELECTOR, '[class*="expand"]')
        print(f"Найдено элементов с 'expand': {len(expanders)}")

        # 4. Ищем SVG элементы (иконки разворачивания)
        svg_elements = self.driver.find_elements(By.TAG_NAME, 'svg')
        print(f"Найдено SVG элементов: {len(svg_elements)}")

        # 5. Сохраняем HTML для анализа
        with open('page_structure.html', 'w', encoding='utf-8') as f:
            f.write(self.driver.page_source)
        print("HTML страницы сохранен в 'page_structure.html'")

    def expand_and_analyze(self):
        """Разворачиваем ставки и анализируем изменения"""
        print("\n=== РАЗВОРАЧИВАНИЕ И АНАЛИЗ ===")

        # Находим и кликаем на все кнопки разворачивания
        expand_buttons = self.driver.find_elements(By.CSS_SELECTOR, 'span.clear-outline--Cqh52.expander--R_AYG')
        print(f"Найдено кнопок разворачивания: {len(expand_buttons)}")

        for i, button in enumerate(expand_buttons):
            try:
                print(f"Кликаем на кнопку {i + 1}...")
                self.driver.execute_script("arguments[0].scrollIntoView();", button)
                time.sleep(0.5)
                button.click()
                time.sleep(1)

                # После клика ищем появившиеся элементы
                new_elements = self.driver.find_elements(By.CSS_SELECTOR, '[class*="event"]')
                print(f"После клика {i + 1} найдено элементов с 'event': {len(new_elements)}")

            except Exception as e:
                print(f"Ошибка при клике на кнопку {i + 1}: {e}")

    def try_different_selectors(self):
        """Пробуем разные селекторы для извлечения данных"""
        print("\n=== ПОИСК ДАННЫХ РАЗНЫМИ СЕЛЕКТОРАМИ ===")

        # Словарь с селекторами для разных типов данных
        selectors = {
            'Время': ['.cellDateTime--aAcVV', '[class*="time"]', '[class*="date"]'],
            'Тип ставки': ['.text--Y2SFL', '[class*="type"]'],
            'Результат': ['.cellResult--RBrFe', '[class*="result"]'],
            'Сумма': ['.cellSum--xyTuh', '[class*="sum"]'],
            'Коэффициент': ['.cellFactor--EzOlj', '[class*="factor"]'],
            'Событие': ['.event-name--Q2Z2Q', '[class*="event"]'],
            'Рынок': ['.cell--fQhDd._cell3--DvPpz', '[class*="market"]']
        }

        for data_type, selector_list in selectors.items():
            print(f"\n{data_type}:")
            for selector in selector_list:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"  Селектор '{selector}': {len(elements)} элементов")
                    for i, elem in enumerate(elements[:2]):
                        print(f"    {i + 1}. {elem.text[:50]}...")
                    break


def main(driver):
    debug_parser = DebugParser(driver)

    # Анализ структуры
    debug_parser.debug_page_structure()

    # Разворачиваем и анализируем
    debug_parser.expand_and_analyze()

    # Пробуем разные селекторы
    debug_parser.try_different_selectors()

    print("\n=== АНАЛИЗ ЗАВЕРШЕН ===")
    print("Проверьте файл 'page_structure.html' для детального анализа")