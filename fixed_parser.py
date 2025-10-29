from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
import csv
import os
import time


class FixedParser:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 15)
        self.csv_file = "bets_data.csv"
        self.processed_bets = set()

    def setup_csv(self):
        """Создание CSV файла с заголовками"""
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerow([
                    'Time', 'BetType', 'Result', 'Stake', 'Payout', 'Coefficient',
                    'EventDate', 'EventName', 'Market'
                ])
            print(f"Создан CSV файл: {self.csv_file}")

    def safe_find_elements(self, selector):
        """Безопасный поиск элементов с обработкой исключений"""
        try:
            return self.driver.find_elements(By.CSS_SELECTOR, selector)
        except:
            return []

    def expand_all_bets_safe(self):
        """Безопасное разворачивание ставок с обновлением элементов"""
        try:
            # Находим кнопки разворачивания
            expand_buttons = self.safe_find_elements('span.clear-outline--Cqh52.expander--R_AYG')
            print(f"Найдено кнопок разворачивания: {len(expand_buttons)}")

            expanded_count = 0
            for i in range(len(expand_buttons)):
                try:
                    # Каждый раз ищем элементы заново
                    current_buttons = self.safe_find_elements('span.clear-outline--Cqh52.expander--R_AYG')
                    if i < len(current_buttons):
                        button = current_buttons[i]
                        if button.is_displayed() and button.is_enabled():
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                            time.sleep(0.3)
                            button.click()
                            time.sleep(0.5)
                            expanded_count += 1
                except StaleElementReferenceException:
                    print(f"Элемент устарел при клике {i + 1}, продолжаем...")
                    continue
                except Exception as e:
                    print(f"Ошибка при клике {i + 1}: {e}")
                    continue

            print(f"Успешно развернуто ставок: {expanded_count}")
            return expanded_count > 0

        except Exception as e:
            print(f"Ошибка при разворачивании ставок: {e}")
            return False

    def parse_bet_data(self):
        """Парсинг данных ставок"""
        print("Начинаем парсинг данных...")

        # Находим все строки с ставками
        bet_rows = self.safe_find_elements('div[class*="betsHistoryItem"]')
        if not bet_rows:
            bet_rows = self.safe_find_elements('div[class*="history-item"]')

        print(f"Найдено строк ставок: {len(bet_rows)}")

        parsed_count = 0
        for i, row in enumerate(bet_rows):
            try:
                # Парсим основную информацию
                main_data = self.parse_main_bet_info(row)
                if not main_data:
                    continue

                # Парсим дополнительную информацию (из развернутой части)
                expanded_data = self.parse_expanded_info(row)

                # Объединяем данные
                combined_data = {**main_data, **expanded_data}

                # Создаем уникальный идентификатор
                bet_id = f"{main_data.get('Time', '')}_{main_data.get('BetType', '')}"

                # Сохраняем если это новая ставка
                if bet_id not in self.processed_bets:
                    if self.save_to_csv(combined_data):
                        self.processed_bets.add(bet_id)
                        parsed_count += 1

            except Exception as e:
                print(f"Ошибка при парсинге строки {i + 1}: {e}")
                continue

        return parsed_count

    def parse_main_bet_info(self, row):
        """Парсинг основной информации о ставке"""
        try:
            data = {}

            # Время
            time_elem = row.find_element(By.CSS_SELECTOR, '.cellDateTime--aAcVV')
            data['Time'] = time_elem.text.strip()

            # Тип ставки
            type_elem = row.find_element(By.CSS_SELECTOR, '.text--Y2SFL')
            data['BetType'] = type_elem.text.strip()

            # Результат
            result_elem = row.find_element(By.CSS_SELECTOR, '.cellResult--RBrFe')
            result_text = result_elem.text.strip()

            # Пропускаем если результат не рассчитан или это заголовок
            if result_text in ['Не рассчитано', 'Расчет', 'РЕЗУЛЬТАТ']:
                return None
            data['Result'] = result_text

            # Сумма ставки и выплата
            sum_elem = row.find_element(By.CSS_SELECTOR, '.cellSum--xyTuh')
            sum_text = sum_elem.text.strip()

            # Парсим сумму и выплату
            if '→' in sum_text or any(char in sum_text for char in ['➞', '->']):
                parts = sum_text.replace('→', '|').replace('➞', '|').replace('->', '|').split('|')
                if len(parts) >= 2:
                    data['Stake'] = parts[0].strip()
                    data['Payout'] = parts[1].strip()
            else:
                data['Stake'] = sum_text
                data['Payout'] = ""

            # Коэффициент
            coef_elem = row.find_element(By.CSS_SELECTOR, '.cellFactor--EzOlj span')
            data['Coefficient'] = coef_elem.text.strip()

            return data

        except Exception as e:
            print(f"Ошибка парсинга основной информации: {e}")
            return None

    def parse_expanded_info(self, row):
        """Парсинг развернутой информации о событии"""
        try:
            data = {
                'EventDate': '',
                'EventName': '',
                'Market': ''
            }

            # Ищем в родительских элементах развернутую информацию
            parent = row
            for _ in range(3):
                try:
                    parent = parent.find_element(By.XPATH, '..')

                    # Ищем дату события
                    try:
                        date_elem = parent.find_element(By.CSS_SELECTOR, '.cell--fQhDd._cell1--QzpZV')
                        data['EventDate'] = date_elem.text.strip()
                    except:
                        pass

                    # Ищем название события
                    try:
                        name_elem = parent.find_element(By.CSS_SELECTOR, '.event-name--Q2Z2Q')
                        data['EventName'] = name_elem.text.replace('\n', ' ').strip()
                    except:
                        pass

                    # Ищем рынок
                    try:
                        market_elem = parent.find_element(By.CSS_SELECTOR, '.cell--fQhDd._cell3--DvPpz')
                        data['Market'] = market_elem.text.strip()
                    except:
                        pass

                except:
                    break

            return data

        except Exception as e:
            print(f"Ошибка парсинга развернутой информации: {e}")
            return data

    def save_to_csv(self, data):
        """Сохранение данных в CSV"""
        try:
            with open(self.csv_file, 'a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerow([
                    data.get('Time', ''),
                    data.get('BetType', ''),
                    data.get('Result', ''),
                    data.get('Stake', ''),
                    data.get('Payout', ''),
                    data.get('Coefficient', ''),
                    data.get('EventDate', ''),
                    data.get('EventName', ''),
                    data.get('Market', '')
                ])
            print(f"✓ Сохранена: {data.get('Time', '')} - {data.get('EventName', '')} - {data.get('Result', '')}")
            return True
        except Exception as e:
            print(f"✗ Ошибка сохранения: {e}")
            return False

    def scroll_for_more_data(self):
        """Прокрутка для загрузки новых данных"""
        try:
            # Прокручиваем основной контейнер
            scroll_container = self.safe_find_elements('div.scroll-area--Wvz4z')[0]
            if scroll_container:
                current_scroll = self.driver.execute_script("return arguments[0].scrollTop", scroll_container)
                scroll_height = self.driver.execute_script("return arguments[0].scrollHeight", scroll_container)

                # Прокручиваем на 80% высоты контейнера
                self.driver.execute_script(
                    "arguments[0].scrollTop = arguments[0].scrollTop + arguments[0].offsetHeight * 0.8",
                    scroll_container)
                time.sleep(3)

                new_scroll = self.driver.execute_script("return arguments[0].scrollTop", scroll_container)
                return new_scroll > current_scroll
            return False

        except Exception as e:
            print(f"Ошибка прокрутки: {e}")
            return False

    def parse_all_data(self):
        """Основной метод парсинга"""
        self.setup_csv()
        total_parsed = 0
        no_new_data_count = 0

        while no_new_data_count < 3:
            print(f"\n=== Итерация парсинга ===")

            # Разворачиваем все ставки
            self.expand_all_bets_safe()
            time.sleep(2)

            # Парсим данные
            new_parsed = self.parse_bet_data()
            total_parsed += new_parsed

            print(f"Парсинг итерации: {new_parsed} новых ставок")

            if new_parsed == 0:
                no_new_data_count += 1
                print(f"Новых данных нет ({no_new_data_count}/3)")
            else:
                no_new_data_count = 0

            # Прокручиваем для загрузки новых данных
            if not self.scroll_for_more_data():
                print("Достигнут конец списка")
                break

        print(f"\n=== ПАРСИНГ ЗАВЕРШЕН ===")
        print(f"Всего обработано ставок: {total_parsed}")
        return total_parsed


def main(driver):
    parser = FixedParser(driver)
    return parser.parse_all_data()