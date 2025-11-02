# main.py
from auto import authenticate
from scroll import ScrollBlock
from parser import FonBetParser
import time
import getpass


def main():
    # Выполняем авторизацию
    print("🔐 Начинаем авторизацию...")
    driver = authenticate()

    if driver:
        try:
            # Запрашиваем количество событий для парсинга
            try:
                max_events = int(
                    input("🎯 Введите количество самых свежих событий для парсинга (по умолчанию 15): ") or "15")
            except ValueError:
                max_events = 15
                print(f"ℹ️ Используется значение по умолчанию: {max_events}")

            # Ждем полной загрузки страницы после авторизации
            print("⏳ Ожидаем загрузку страницы...")
            time.sleep(5)

            # Сначала выполняем прокрутку вниз до конца, чтобы загрузились все события
            print("📜 Выполняем прокрутку для загрузки всех ставок...")
            scroll_handler = ScrollBlock(driver)
            if scroll_handler.find_block():
                print("⬇️ Прокручиваем вниз до конца...")
                scroll_handler.scroll_down_gradual()
                time.sleep(2)

                # Возвращаемся на самый верх к самым свежим событиям
                print("⬆️ Возвращаемся к самым свежим событиям...")
                scroll_handler.scroll_to_top()
                time.sleep(2)

            # Запускаем парсинг самых свежих событий
            print(f"🚀 Запускаем парсинг {max_events} самых свежих событий...")
            parser = FonBetParser(driver, max_events=max_events)
            parser.parse_bets()

            # Отображаем результаты
            parser.display_parsed_data()

            # Сохраняем в CSV
            csv_filename = input("💾 Введите имя CSV файла (по умолчанию fon_bet_data2.csv): ") or "fon_bet_data2.csv"
            parser.save_to_csv(csv_filename)

            print("\n✅ Парсинг завершен успешно!")

        except Exception as e:
            print(f"❌ Произошла ошибка: {e}")

        finally:
            # Закрываем браузер
            close = input("🔒 Закрыть браузер? (y/n): ").lower()
            if close == 'y':
                driver.quit()
                print("👋 Браузер закрыт.")
            else:
                print("ℹ️ Браузер остается открытым.")

    else:
        print("❌ Не удалось выполнить авторизацию!")


if __name__ == "__main__":
    main()