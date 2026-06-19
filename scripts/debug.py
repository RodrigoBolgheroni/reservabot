# scripts/debug.py
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

ROOT = Path(__file__).resolve().parents[1]
profile_dir = ROOT / "data/chrome_profile_debug"

options = webdriver.ChromeOptions()
options.add_argument(f"--user-data-dir={profile_dir}")
options.add_argument("--profile-directory=Default")
options.add_argument("--disable-notifications")
options.add_argument("--start-maximized")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()), options=options
)
driver.get("https://web.whatsapp.com")

input("\n>>> Abra a conversa. Pressione Enter...")

resultado = driver.execute_script("""
    const containers = document.querySelectorAll('[data-testid="msg-container"]');
    const info = [];
    for (const c of containers) {
        const copyable = c.querySelector('.copyable-text');
        if (!copyable) continue;

        // Pega todos os filhos com data-testid dentro do copyable
        const filhos = copyable.querySelectorAll('[data-testid]');
        const testids = Array.from(filhos).map(el => ({
            testid: el.getAttribute('data-testid'),
            text: el.innerText.substring(0, 40),
            tag: el.tagName
        }));

        info.push({
            texto_completo: copyable.innerText.substring(0, 80),
            testids: testids
        });
        if (info.length >= 5) break;
    }
    return info;
""")

for i, item in enumerate(resultado):
    print(f"\n[{i+1}] texto completo: {item['texto_completo']!r}")
    for t in item['testids']:
        print(f"     testid={t['testid']!r:40s} tag={t['tag']:6s} text={t['text']!r}")

input("\nPressione Enter para fechar...")
driver.quit()