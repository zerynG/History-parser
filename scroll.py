from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time


class ScrollBlock:
    def __init__(self, driver):
        self.driver = driver
        self.scroll_block = None

    def find_block(self):
        try:
            # Используем более точный селектор для нового HTML
            self.scroll_block = WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR,
                    'div.scroll-area__view-port__default--J1yYl._vertical-overflow--MM_JO'
                ))
            )
            return True
        except Exception as e:
            print(f"Ошибка при поиске блока: {e}")
            return False

    def scroll_down(self):
        try:
            # Плавная прокрутка вниз
            self.driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight",
                self.scroll_block
            )
            time.sleep(3)  # Ждем загрузки контента

            # Проверяем, не подгрузился ли новый контент
            while True:
                last_height = self.scroll_block.size['height']
                time.sleep(2)
                self.driver.execute_script(
                    "arguments[0].scrollTop = arguments[0].scrollHeight",
                    self.scroll_block
                )
                new_height = self.scroll_block.size['height']
                if new_height == last_height:
                    break
        except Exception as e:
            print(f"Ошибка при прокрутке вниз: {e}")

    def scroll_up(self):
        try:
            # Плавная прокрутка вверх
            self.driver.execute_script(
                "arguments[0].scrollTop = 0",
                self.scroll_block
            )
            time.sleep(2)  # Ждем немного
        except Exception as e:
            print(f"Ошибка при прокрутке вверх: {e}")

    def start_scrolling(self):
        if self.find_block():
            try:
                while True:
                    self.scroll_down()
                    self.scroll_up()
            except Exception as e:
                print(f"Критическая ошибка: {e}")

