from playwright.sync_api import sync_playwright
from pathlib import Path
def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page= browser.new_page()
        page.goto('https://jp.mercari.com/?')
        image_path = Path("test.jpg").resolve()
        #page.wait_for_timeout(1000)
        #text=page.get_by_text('￥*')
        """ text=page.locator('input[type="text"]').nth(0)
        text.fill("バッグ") 
        page.wait_for_timeout(1000)
        push_button=page.locator('div.merIcon').nth(0)
        push_button.click()
        page.wait_for_timeout(5000)
        print(page.text_content('body')) """
        """ with page.expect_file_chooser() as fc_info:
            text=page.locator('button[aria-label="画像からさがす"]')
            text.click()
            page.wait_for_timeout(1000) """
        """ print('Click')
            text=page.locator('button:has-text("画像を選択する")').nth(0)
            text.click()
            print('click') """
        """ file_chooser = fc_info.value
        file_chooser.set_files(str(image_path)) """
        text=page.locator('button[aria-label="画像からさがす"]')
        text.click()
        page.set_input_files('input[type="file"]', str(image_path))
        result_title = []
        result_price = []
        base_url='https://jp.mercari.com/'
        #page.locator('a.sc-bcd1c877-1 lpjZwE').all()
        page.wait_for_timeout(3000)
        for url in page.locator('a[data-location="image_search:similar_looks_modal:item_thumbnail"]').all()[0:3]:
            print(url)
        
            with browser.new_page() as new1:
                new1.goto(base_url+url.get_attribute('href'))
                #new1.wait_for_timeout(2000)
                result_title.append(new1.locator('h1').text_content())
                result_price.append(new1.locator('span.currency~span').text_content())
            
        print(result_title)
        print(result_price)
        page.wait_for_timeout(1000)
        with open('output.html','w',encoding='utf-8') as f:
            f.write(page.content())
if __name__ == main():
    main()