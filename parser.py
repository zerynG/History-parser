# parser.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
import csv
import os
import time
from datetime import datetime


class FonBetParser:
    def __init__(self, driver, max_events=15):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
        self.max_events = max_events
        self.parsed_events = set()
        self.data = []

    def get_coupon_numbers_from_page(self):
        """Получает все номера купонов со страницы без работы с элементами"""
        try:
            script = """
            var coupons = [];
            var elements = document.querySelectorAll('div.row--ybiPS .cellCouponNumber--K_lV2 span');
            for (var i = 0; i < elements.length; i++) {
                coupons.push(elements[i].textContent.trim());
            }
            return coupons;
            """
            coupon_numbers = self.driver.execute_script(script)
            print(f"Найдено номеров купонов на странице: {len(coupon_numbers)}")
            return coupon_numbers
        except Exception as e:
            print(f"Ошибка при получении номеров купонов: {e}")
            return []

    def get_main_info_by_coupon(self, coupon_number):
        """Получает основную информацию о ставке по номеру купона используя JavaScript"""
        try:
            script = f"""
            var coupon = "{coupon_number}";
            var rows = document.querySelectorAll('div.row--ybiPS');

            for (var i = 0; i < rows.length; i++) {{
                var row = rows[i];
                var couponElement = row.querySelector('.cellCouponNumber--K_lV2 span');
                if (couponElement && couponElement.textContent.trim() === coupon) {{
                    var timeElem = row.querySelector('.cellDateTime--aAcVV');
                    var typeElem = row.querySelector('.cellPariType--NT1UE .text--Y2SFL');
                    var descElem = row.querySelector('.cellDescription--qMVcZ .text--Y2SFL');
                    var factorElem = row.querySelector('.cellFactor--EzOlj span');
                    var resultElem = row.querySelector('.cellResult--RBrFe');
                    var sumElem = row.querySelector('.cellSum--xyTuh');

                    // Правильно извлекаем сумму ставки и выигрыш
                    var stakeAmount = '';
                    var winAmount = '';

                    if (sumElem) {{
                        var grayedElement = sumElem.querySelector('.grayed--i1Uac');
                        var primaryRow = sumElem.querySelector('.sum-row-primary--l0hdi');

                        if (grayedElement) {{
                            stakeAmount = grayedElement.textContent.trim();
                        }}

                        if (primaryRow) {{
                            // Берем текст из primaryRow, исключая grayed элемент
                            var primaryText = primaryRow.textContent.trim();
                            if (grayedElement) {{
                                primaryText = primaryText.replace(grayedElement.textContent.trim(), '').trim();
                            }}
                            winAmount = primaryText;
                        }}
                    }}

                    return {{
                        time: timeElem ? timeElem.textContent.trim() : '',
                        pari_type: typeElem ? typeElem.textContent.trim() : '',
                        description: descElem ? descElem.textContent.trim() : '',
                        factor: factorElem ? factorElem.textContent.trim() : '',
                        result: resultElem ? resultElem.textContent.trim() : '',
                        stake_amount: stakeAmount,
                        win_amount: winAmount,
                        coupon_number: coupon
                    }};
                }}
            }}
            return null;
            """

            main_info = self.driver.execute_script(script)
            return main_info

        except Exception as e:
            print(f"Ошибка при получении основной информации для {coupon_number}: {e}")
            return None

    def expand_bet_by_coupon(self, coupon_number):
        """Разворачивает ставку по номеру купона используя JavaScript"""
        try:
            script = f"""
            var coupon = "{coupon_number}";
            var rows = document.querySelectorAll('div.row--ybiPS');

            for (var i = 0; i < rows.length; i++) {{
                var row = rows[i];
                var couponElement = row.querySelector('.cellCouponNumber--K_lV2 span');
                if (couponElement && couponElement.textContent.trim() === coupon) {{
                    var expander = row.querySelector('.expander--R_AYG');
                    if (expander) {{
                        expander.click();
                        return true;
                    }}
                }}
            }}
            return false;
            """

            result = self.driver.execute_script(script)
            time.sleep(2)  # Ждем загрузки деталей
            return result

        except Exception as e:
            print(f"Ошибка при разворачивании ставки {coupon_number}: {e}")
            return False

    def get_expanded_details(self):
        """Получает детальную информацию из развернутого блока"""
        try:
            script = """
            var detailBlock = document.querySelector('div.data--SaCy0');
            if (!detailBlock) return null;

            var startTimeElem = detailBlock.querySelector('._cell1--QzpZV:not(._header--Rih2b)');
            var eventElem = detailBlock.querySelector('.event-name--Q2Z2Q');
            var pariElem = detailBlock.querySelector('._cell3--DvPpz:not(._header--Rih2b)');
            var factorElem = detailBlock.querySelector('.factor-value--FOM8c');
            var scoreElem = detailBlock.querySelector('._cell5--xC26c:not(._header--Rih2b)');
            var resultElem = detailBlock.querySelector('._cell6--x_CDX:not(._header--Rih2b)');

            return {
                start_time: startTimeElem ? startTimeElem.textContent.trim() : '',
                event: eventElem ? eventElem.textContent.trim() : '',
                pari: pariElem ? pariElem.textContent.trim() : '',
                detail_factor: factorElem ? factorElem.textContent.trim() : '',
                score: scoreElem ? scoreElem.textContent.trim() : '',
                detail_result: resultElem ? resultElem.textContent.trim() : ''
            };
            """

            details = self.driver.execute_script(script)
            return details

        except Exception as e:
            print(f"Ошибка при получении деталей: {e}")
            return None

    def close_all_expanded_bets(self):
        """Закрывает все развернутые ставки"""
        try:
            script = """
            var expandedBets = document.querySelectorAll('div.row--ybiPS._expanded--nyYLU');
            for (var i = 0; i < expandedBets.length; i++) {
                var expander = expandedBets[i].querySelector('.expander--R_AYG');
                if (expander) {
                    expander.click();
                }
            }
            return expandedBets.length;
            """
            closed_count = self.driver.execute_script(script)
            time.sleep(0.5)
            return closed_count > 0
        except Exception as e:
            print(f"Ошибка при закрытии ставок: {e}")
            return False

    def scroll_to_top(self):
        """Прокрутка на самый верх"""
        try:
            scroll_block = self.driver.find_element(By.CSS_SELECTOR,
                                                    'div.scroll-area__view-port__default--J1yYl._vertical-overflow--MM_JO')
            self.driver.execute_script("arguments[0].scrollTop = 0;", scroll_block)
            time.sleep(2)
            print("✅ Прокрутка на верх завершена")
        except Exception as e:
            print(f"❌ Ошибка при прокрутке на верх: {e}")

    def load_more_events(self):
        """Загрузка дополнительных событий через прокрутку"""
        try:
            script = """
            var scrollBlock = document.querySelector('div.scroll-area__view-port__default--J1yYl._vertical-overflow--MM_JO');
            if (!scrollBlock) return false;

            var currentScroll = scrollBlock.scrollTop;
            var scrollHeight = scrollBlock.scrollHeight;
            var clientHeight = scrollBlock.clientHeight;

            if (currentScroll + clientHeight >= scrollHeight - 100) {
                return false; // Достигнут конец
            }

            scrollBlock.scrollTop = currentScroll + 1500;
            return true;
            """

            result = self.driver.execute_script(script)
            time.sleep(3)  # Ждем загрузки новых событий

            if result:
                print("🔄 Загружены новые события")
            else:
                print("📜 Достигнут конец списка")

            return result

        except Exception as e:
            print(f"⚠️ Ошибка при загрузке новых событий: {e}")
            return False

    def parse_bets(self):
        """Основной метод парсинга ставок используя JavaScript подход"""
        print(f"🎯 Начинаем парсинг {self.max_events} самых свежих событий...")

        # Сначала прокручиваем на самый верх
        self.scroll_to_top()
        time.sleep(2)

        parsed_count = 0
        load_attempts = 0
        max_load_attempts = 3

        while parsed_count < self.max_events and load_attempts < max_load_attempts:
            print(f"\n🔍 Поиск ставок (попытка загрузки {load_attempts + 1})...")

            # Получаем все номера купонов со страницы
            coupon_numbers = self.get_coupon_numbers_from_page()
            if not coupon_numbers:
                print("❌ Не найдено ставок для парсинга")
                if self.load_more_events():
                    load_attempts += 1
                    continue
                else:
                    break

            print(f"📋 Найдено {len(coupon_numbers)} ставок для обработки")

            # Обрабатываем ставки по порядку
            for coupon_number in coupon_numbers:
                if parsed_count >= self.max_events:
                    break

                if coupon_number in self.parsed_events:
                    continue

                print(f"\n📝 Обрабатываем ставку {parsed_count + 1}/{self.max_events}...")
                print(f"🎫 Номер пари: {coupon_number}")

                try:
                    # Получаем основную информацию
                    main_info = self.get_main_info_by_coupon(coupon_number)
                    if not main_info:
                        print(f"❌ Не удалось получить основную информацию для {coupon_number}")
                        continue

                    # Пропускаем ставки с результатом "Не рассчитано"
                    if "Не рассчитано" in main_info.get('result', ''):
                        print(f"⏳ Пропускаем ставку {coupon_number} - результат не рассчитан")
                        self.parsed_events.add(coupon_number)
                        continue

                    print(f"✅ Основная информация получена для {coupon_number}")
                    print(f"💰 Сумма ставки: {main_info.get('stake_amount', 'N/A')}")
                    print(f"💰 Выигрыш: {main_info.get('win_amount', 'N/A')}")

                    # Разворачиваем детали
                    if self.expand_bet_by_coupon(coupon_number):
                        # Получаем детальную информацию
                        detail_info = self.get_expanded_details()

                        if detail_info:
                            # Объединяем основную и детальную информацию
                            combined_info = {**main_info, **detail_info, 'expanded': True}
                            self.data.append(combined_info)
                            self.parsed_events.add(coupon_number)
                            parsed_count += 1
                            print(f"🎉 Парсинг завершен для ставки {coupon_number} ({parsed_count}/{self.max_events})")
                        else:
                            print(f"⚠️ Не удалось извлечь детали для {coupon_number}")
                            # Сохраняем хотя бы основную информацию
                            main_info['expanded'] = False
                            self.data.append(main_info)
                            self.parsed_events.add(coupon_number)
                            parsed_count += 1
                    else:
                        print(f"⚠️ Не удалось развернуть детали для {coupon_number}")
                        # Сохраняем хотя бы основную информацию
                        main_info['expanded'] = False
                        self.data.append(main_info)
                        self.parsed_events.add(coupon_number)
                        parsed_count += 1

                    # Закрываем все открытые ставки
                    self.close_all_expanded_bets()
                    time.sleep(0.5)

                except Exception as e:
                    print(f"❌ Ошибка при парсинге ставки {coupon_number}: {e}")
                    continue

            # Если обработали все доступные ставки, но нужно еще
            if parsed_count < self.max_events:
                print(f"\n📜 Нужно больше событий ({parsed_count}/{self.max_events}), загружаем...")
                if self.load_more_events():
                    load_attempts += 1
                    time.sleep(3)
                else:
                    print("📜 Больше событий загрузить не удалось")
                    break

        print(f"\n✅ Парсинг завершен. Обработано событий: {len(self.data)}")

    def save_to_csv(self, filename="fon_bet_data.csv"):
        """Сохранение данных в CSV файл"""
        if not self.data:
            print("❌ Нет данных для сохранения")
            return

        # Обновляем поля для CSV с раздельными суммами
        fieldnames = [
            'coupon_number', 'time', 'pari_type', 'description', 'factor', 'result',
            'stake_amount', 'win_amount',  # Раздельные поля для суммы ставки и выигрыша
            'start_time', 'event', 'pari', 'detail_factor', 'score', 'detail_result', 'expanded'
        ]

        file_exists = os.path.isfile(filename)

        try:
            # Если файл существует, читаем его чтобы определить структуру
            if file_exists:
                with open(filename, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()
                    # Если в существующем файле старая структура, создаем новый файл
                    if 'sum' in first_line and ('stake_amount' not in first_line or 'win_amount' not in first_line):
                        # Создаем backup старого файла
                        backup_name = filename.replace('.csv', '_backup.csv')
                        os.rename(filename, backup_name)
                        print(f"💾 Создан backup старого файла: {backup_name}")
                        file_exists = False

            with open(filename, 'a', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                if not file_exists:
                    writer.writeheader()

                for row in self.data:
                    # Создаем новую строку с правильной структурой
                    new_row = {}
                    for field in fieldnames:
                        if field in ['stake_amount', 'win_amount']:
                            # Для новых полей используем значения из данных
                            new_row[field] = row.get(field, '')
                        else:
                            # Для старых полей копируем значения
                            new_row[field] = row.get(field, '')
                    writer.writerow(new_row)

            print(f"💾 Данные сохранены в файл: {filename}")
            print(f"📊 Добавлено записей: {len(self.data)}")

        except Exception as e:
            print(f"❌ Ошибка при сохранении в CSV: {e}")

    def display_parsed_data(self):
        """Отображение спарсенных данных в консоли"""
        if not self.data:
            print("❌ Нет данных для отображения")
            return

        print("\n" + "=" * 120)
        print("📋 СПАРСЕННЫЕ ДАННЫЕ (САМЫЕ СВЕЖИЕ):")
        print("=" * 120)

        for i, bet in enumerate(self.data, 1):
            print(f"\n--- Ставка #{i} ---")
            print(f"🎫 Номер пари: {bet.get('coupon_number', 'N/A')}")
            print(f"🕒 Время ставки: {bet.get('time', 'N/A')}")
            print(f"📝 Тип пари: {bet.get('pari_type', 'N/A')}")
            print(f"📄 Описание: {bet.get('description', 'N/A')}")
            print(f"📈 Коэффициент: {bet.get('factor', 'N/A')}")
            print(f"🎯 Результат: {bet.get('result', 'N/A')}")
            print(f"💰 Сумма ставки: {bet.get('stake_amount', 'N/A')}")
            print(f"💰 Выигрыш: {bet.get('win_amount', 'N/A')}")

            if bet.get('expanded'):
                print(f"⏰ Время начала: {bet.get('start_time', 'N/A')}")
                print(f"🏆 Событие: {bet.get('event', 'N/A')}")
                print(f"🎲 Пари: {bet.get('pari', 'N/A')}")
                print(f"📊 Коэффициент (детали): {bet.get('detail_factor', 'N/A')}")
                print(f"📋 Счет: {bet.get('score', 'N/A')}")
                print(f"✅ Результат (детали): {bet.get('detail_result', 'N/A')}")