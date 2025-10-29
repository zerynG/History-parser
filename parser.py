from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import csv
import os
import time


class DataParser:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
        self.csv_file = "bets_data.csv"
        self.processed_bets = set()

    def setup_csv(self):
        """Создание CSV файла с заголовками если он не существует"""
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerow([
                    'Time', 'BetType', 'Result', 'Stake', 'Payout', 'Coefficient',
                    'EventDate', 'EventName', 'Market'
                ])

    def scroll_container(self):
        """Прокрутка контейнера с событиями"""
        try:
            scroll_container = self.wait.until(EC.presence_of_element_located((
                By.CSS_SELECTOR,
                'body > application > div.widget--osItK > div.widget--osItK.scroll-area--Wvz4z > div > div > div > div.widget--osItK.panel--WQyQP > div > div > div > div > div > div > div > div.children--ZJQYU > div > div.widget--osItK.page-content--LZuRS > div.main--_KTOU > div'
            )))

            # Прокрутка вниз
            self.driver.execute_script("""
                arguments[0].scrollTop = arguments[0].scrollTop + arguments[0].offsetHeight;
            """, scroll_container)

            time.sleep(2)
            return True

        except Exception as e:
            print(f"Ошибка при прокрутке: {e}")
            return False

    def expand_all_bets(self):
        """Разворачивание всех доступных ставок"""
        try:
            expand_buttons = self.driver.find_elements(
                By.CSS_SELECTOR,
                'span.clear-outline--Cqh52.expander--R_AYG'
            )

            expanded_count = 0
            for button in expand_buttons:
                try:
                    # Проверяем, свернут ли элемент (иконка указывает вниз когда свернуто)
                    svg = button.find_element(By.TAG_NAME, 'svg')
                    if 'icon_expanded--HTJXV' not in svg.get_attribute('class'):
                        button.click()
                        time.sleep(0.5)
                        expanded_count += 1
                except Exception as e:
                    continue

            print(f"Развернуто ставок: {expanded_count}")
            return expanded_count > 0

        except Exception as e:
            print(f"Ошибка при разворачивании ставок: {e}")
            return False

    def collapse_all_bets(self):
        """Сворачивание всех развернутых ставок"""
        try:
            expand_buttons = self.driver.find_elements(
                By.CSS_SELECTOR,
                'span.clear-outline--Cqh52.expander--R_AYG'
            )

            for button in expand_buttons:
                try:
                    svg = button.find_element(By.TAG_NAME, 'svg')
                    if 'icon_expanded--HTJXV' in svg.get_attribute('class'):
                        button.click()
                        time.sleep(0.2)
                except Exception:
                    continue

            return True

        except Exception as e:
            print(f"Ошибка при сворачивании ставок: {e}")
            return False

    def get_bet_identifier(self, bet_element):
        """Создание уникального идентификатора для ставки"""
        try:
            time_element = bet_element.find_element(By.CSS_SELECTOR, '.cellDateTime--aAcVV')
            bet_type = bet_element.find_element(By.CSS_SELECTOR, '.text--Y2SFL')
            return f"{time_element.text}_{bet_type.text}"
        except:
            return None

    def parse_main_bet_info(self, bet_element):
        """Извлечение основной информации о ставке"""
        try:
            # Время ставки
            time_element = bet_element.find_element(By.CSS_SELECTOR, '.cellDateTime--aAcVV')
            bet_time = time_element.text

            # Тип ставки
            bet_type_element = bet_element.find_element(By.CSS_SELECTOR, '.text--Y2SFL')
            bet_type = bet_type_element.text

            # Результат
            result_element = bet_element.find_element(By.CSS_SELECTOR, '.cellResult--RBrFe')
            result = result_element.text

            # Пропускаем если результат не рассчитан
            if result in ['Не рассчитано', 'Расчет']:
                return None

            # Сумма ставки и выплата
            sum_element = bet_element.find_element(By.CSS_SELECTOR, '.cellSum--xyTuh')
            sum_text = sum_element.text.strip()

            # Разделяем сумму ставки и выплату
            stake = ""
            payout = ""
            if '→' in sum_text or '➞' in sum_text:
                parts = sum_text.replace('→', '|').replace('➞', '|').split('|')
                if len(parts) >= 2:
                    stake = parts[0].strip()
                    payout = parts[1].strip()
            else:
                stake = sum_text

            # Коэффициент
            coefficient_element = bet_element.find_element(By.CSS_SELECTOR, '.cellFactor--EzOlj span')
            coefficient = coefficient_element.text

            return {
                'Time': bet_time,
                'BetType': bet_type,
                'Result': result,
                'Stake': stake,
                'Payout': payout,
                'Coefficient': coefficient
            }

        except Exception as e:
            print(f"Ошибка при парсинге основной информации: {e}")
            return None

    def parse_expanded_bet_info(self, bet_element):
        """Извлечение информации из развернутой ставки"""
        try:
            # Ищем родительский контейнер развернутой ставки
            expanded_section = bet_element.find_element(By.XPATH,
                                                        './following-sibling::div//div[contains(@class, "event-name--Q2Z2Q")]')

            # Дата события
            event_date_element = expanded_section.find_element(By.XPATH,
                                                               './/preceding::div[contains(@class, "cell--fQhDd _cell1--QzpZV")][1]')
            event_date = event_date_element.text

            # Название события
            event_name_element = expanded_section.find_element(By.CLASS_NAME, 'event-name--Q2Z2Q')
            event_name = event_name_element.text.replace('\n', ' ').strip()

            # Рынок
            market_element = expanded_section.find_element(By.XPATH,
                                                           './/following::div[contains(@class, "cell--fQhDd _cell3--DvPpz")][1]')
            market = market_element.text

            return {
                'EventDate': event_date,
                'EventName': event_name,
                'Market': market
            }

        except Exception as e:
            print(f"Ошибка при парсинге развернутой информации: {e}")
            return {
                'EventDate': '',
                'EventName': '',
                'Market': ''
            }

    def save_to_csv(self, data):
        """Сохранение данных в CSV файл"""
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
            print(f"Сохранена ставка: {data.get('Time', '')} - {data.get('EventName', '')}")
            return True
        except Exception as e:
            print(f"Ошибка при сохранении в CSV: {e}")
            return False

    def parse_all_bets(self):
        """Основной метод парсинга всех ставок"""
        self.setup_csv()
        total_parsed = 0
        no_new_data_count = 0

        while no_new_data_count < 3:  # Останавливаемся после 3 прокруток без новых данных
            print("Начинаем парсинг новой порции данных...")

            # Разворачиваем все ставки
            self.expand_all_bets()
            time.sleep(2)

            # Ищем все контейнеры ставок
            bet_containers = self.driver.find_elements(
                By.CSS_SELECTOR,
                'div[class*="betsHistoryItem"]'
            )

            new_bets_found = 0

            for bet in bet_containers:
                try:
                    # Получаем идентификатор ставки
                    bet_id = self.get_bet_identifier(bet)
                    if not bet_id or bet_id in self.processed_bets:
                        continue

                    # Парсим основную информацию
                    main_info = self.parse_main_bet_info(bet)
                    if not main_info:
                        continue

                    # Парсим развернутую информацию
                    expanded_info = self.parse_expanded_bet_info(bet)

                    # Объединяем данные
                    combined_data = {**main_info, **expanded_info}

                    # Сохраняем в CSV
                    if self.save_to_csv(combined_data):
                        self.processed_bets.add(bet_id)
                        new_bets_found += 1
                        total_parsed += 1

                except Exception as e:
                    print(f"Ошибка при обработке ставки: {e}")
                    continue

            print(f"Найдено новых ставок: {new_bets_found}")

            if new_bets_found == 0:
                no_new_data_count += 1
                print(f"Новых данных не найдено. Попытка {no_new_data_count}/3")
            else:
                no_new_data_count = 0

            # Прокручиваем для загрузки новых данных
            if not self.scroll_container():
                break

            # Сворачиваем все ставки перед следующей итерацией
            self.collapse_all_bets()
            time.sleep(1)

        print(f"Парсинг завершен. Всего обработано ставок: {total_parsed}")
        return total_parsed


def main(driver):
    """Основная функция для запуска парсера"""
    parser = DataParser(driver)
    return parser.parse_all_bets()


if __name__ == "__main__":
    print("Этот файл должен запускаться через основной запускатель")
    print("Для тестирования убедитесь, что авторизация выполнена и драйвер передан")