# from flask import Flask, request, jsonify, send_file
# from flask_cors import CORS
# from bs4 import BeautifulSoup
# from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
# import json
# import csv
# import io
# import os
# import re
# import requests
# from openai import OpenAI

# app = Flask(__name__)
# CORS(app)

# # ─────────────────────────────────────────────────────────────────────────────
# # COOKIE / CONSENT BANNER DISMISSAL
# # ─────────────────────────────────────────────────────────────────────────────
# CONSENT_SELECTORS = [
#     # OneTrust (the one blocking you)
#     "#onetrust-accept-btn-handler",
#     ".onetrust-accept-btn-handler",
#     "button#accept-recommended-btn-handler",
#     # Generic patterns
#     "[id*='accept'][id*='cookie']",
#     "[class*='accept'][class*='cookie']",
#     "[id*='cookie-accept']",
#     "[class*='cookie-accept']",
#     "button[aria-label*='Accept']",
#     "button[aria-label*='accept']",
#     # Common button texts handled via JS click
# ]

# CONSENT_BUTTON_TEXTS = [
#     "accept all",
#     "accept all cookies", 
#     "accept cookies",
#     "i accept",
#     "allow all",
#     "allow all cookies",
#     "agree and continue",
#     "i agree",
#     "allow cookies",
#     "accept & continue",
#     "accept and continue",
#     "got it",
#     # Removed: "ok", "agree", "next" — too generic and cause false matches
#     # Removed: "privacy & cookies statement" — that's a LINK not a dismiss button
# ]

# def dismiss_consent_banner(page) -> bool:
#     """
#     Try to dismiss cookie/consent banners.
#     Returns True if something was dismissed.
#     """
#     for selector in CONSENT_SELECTORS:
#         try:
#             el = page.query_selector(selector)
#             if el and el.is_visible():
#                 el.click()
#                 page.wait_for_timeout(1000)
#                 print(f"[consent] Dismissed via selector: {selector}")
#                 return True
#         except Exception:
#             continue

#     try:
#         buttons = page.query_selector_all("button, a[role='button'], a")
#         for btn in buttons:
#             try:
#                 text = (btn.inner_text() or "").strip().lower()
#                 if any(pat in text for pat in CONSENT_BUTTON_TEXTS):
#                     if btn.is_visible():
#                         btn.click()
#                         page.wait_for_timeout(1000)
#                         print(f"[consent] Dismissed via text match: '{text}'")
#                         return True
#             except Exception:
#                 continue
#     except Exception:
#         pass

#     try:
#         removed = page.evaluate("""
#             () => {
#                 const ids = ['onetrust-consent-sdk', 'onetrust-banner-sdk',
#                              'cookie-banner', 'cookie-consent', 'gdpr-banner',
#                              'consent-banner', 'cc-banner'];
#                 let removed = 0;
#                 ids.forEach(id => {
#                     const el = document.getElementById(id);
#                     if (el) { el.remove(); removed++; }
#                 });
#                 // Also remove any fixed/sticky overlays blocking clicks
#                 document.querySelectorAll(
#                     '[class*="consent"], [class*="cookie"], [class*="gdpr"], ' +
#                     '[class*="onetrust"], [id*="consent"], [id*="cookie"]'
#                 ).forEach(el => { el.remove(); removed++; });
#                 // Restore body scroll in case banner locked it
#                 document.body.style.overflow = 'auto';
#                 return removed;
#             }
#         """)
#         if removed > 0:
#             page.wait_for_timeout(800)
#             print(f"[consent] Nuked {removed} overlay element(s) via JS")
#             return True
#     except Exception as e:
#         print(f"[consent] JS removal failed: {e}")

#     return False

# # def find_load_more_button(page):
# #     """
# #     Use AI to identify the load-more / pagination button from all visible buttons.
# #     Returns the Playwright element if found, None otherwise.
# #     """
# #     candidates = page.query_selector_all(
# #         "button, a[role='button'], a, input[type='button'], input[type='submit'], [role='button']"
# #     )

# #     button_list = []
# #     elements = []

# #     for el in candidates:
# #         try:
# #             if not el.is_visible():
# #                 continue
# #             text = (el.inner_text() or el.get_attribute("value") or el.get_attribute("aria-label") or "").strip()
# #             if not text or len(text) > 100:  # skip empty or huge text blocks
# #                 continue
# #             button_list.append(text)
# #             elements.append(el)
# #         except Exception:
# #             continue

# #     if not button_list:
# #         return None

# #     try:
# #         prompt = f"""You are analyzing buttons/links on a webpage.
# # Which of these buttons/links is used to load more content, show more results, or go to the next page?

# # Buttons found:
# # {json.dumps(button_list, indent=2)}

# # Reply with ONLY the exact text of the load-more button, or reply with "NONE" if none of them load more content.
# # Do not explain. Just the exact text or NONE."""

# #         response = client.chat.completions.create(
# #             model="gpt-4o-mini",
# #             messages=[{"role": "user", "content": prompt}],
# #             temperature=0,
# #             max_tokens=50,
# #         )

# #         answer = response.choices[0].message.content.strip().strip('"').strip("'")
# #         print(f"[find_load_more_button] AI picked: '{answer}'")

# #         if answer.upper() == "NONE" or not answer:
# #             return None

# #         # Match back to the actual element
# #         for i, text in enumerate(button_list):
# #             if text.strip().lower() == answer.strip().lower():
# #                 return elements[i]

# #         # Fuzzy fallback — if AI answer is contained in button text or vice versa
# #         for i, text in enumerate(button_list):
# #             if answer.lower() in text.lower() or text.lower() in answer.lower():
# #                 return elements[i]

# #     except Exception as e:
# #         print(f"[find_load_more_button] AI detection failed: {e}")

# #     return None

# # def fetch_page(url: str, max_clicks: int = 25) -> str:
# #     with sync_playwright() as p:
# #         browser = p.chromium.launch(
# #             headless=True,
# #             args=["--no-sandbox", "--disable-setuid-sandbox"],
# #         )
# #         context = browser.new_context(
# #             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
# #             viewport={"width": 1280, "height": 800},
# #         )
# #         page = context.new_page()

# #         try:
# #             page.goto(url, timeout=30000, wait_until="networkidle")
# #         except PlaywrightTimeoutError:
# #             pass
# #         page.wait_for_timeout(3000)

# #         dismiss_consent_banner(page)
# #         page.wait_for_timeout(1500)

# #         clicks = 0
# #         consecutive_failures = 0
# #         # Ask AI to find button only ONCE first, then reuse the text for speed
# #         cached_button_text = None

# #         while clicks < max_clicks:
# #             page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
# #             page.wait_for_timeout(1500)
# #             dismiss_consent_banner(page)

# #             before_chars = page.evaluate("document.body.innerText.length")
# #             before_items = page.evaluate(
# #     "() => document.querySelectorAll("
# #     "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
# #     " [class*=\"result\"], [class*=\"listing\"], tr').length"
# # )

# #             if cached_button_text is None:
# #                 load_more_btn = find_load_more_button(page)
# #                 if load_more_btn:
# #                     try:
# #                         cached_button_text = load_more_btn.inner_text().strip()
# #                         print(f"[fetch_page] AI identified button: '{cached_button_text}'")
# #                     except Exception:
# #                         pass
# #             else:
# #                 load_more_btn = None
# #                 candidates = page.query_selector_all(
# #                     "button, a[role='button'], a, input[type='button'], [role='button']"
# #                 )
# #                 for el in candidates:
# #                     try:
# #                         if not el.is_visible():
# #                             continue
# #                         text = (el.inner_text() or "").strip()
# #                         if text.lower() == cached_button_text.lower():
# #                             load_more_btn = el
# #                             break
# #                     except Exception:
# #                         continue

# #             if not load_more_btn:
# #                 print(f"[fetch_page] No load-more button found. Done at {clicks} clicks.")
# #                 break

# #             try:
# #                 load_more_btn.scroll_into_view_if_needed()
# #                 page.wait_for_timeout(300)
# #                 try:
# #                     load_more_btn.click(timeout=5000)
# #                 except Exception:
# #                     page.evaluate("(el) => el.click()", load_more_btn)
# #                     print("[fetch_page] Used JS click fallback")
# #             except Exception as e:
# #                 print(f"[fetch_page] Click failed: {e}")
# #                 consecutive_failures += 1
# #                 if consecutive_failures >= 3:
# #                     break
# #                 continue

# #             new_items_loaded = False
# #             for attempt in range(16):
# #                 page.wait_for_timeout(500)
# #                 try:
# #                     page.wait_for_load_state("networkidle", timeout=1000)
# #                 except Exception:
# #                     pass

# #                 after_chars = page.evaluate("document.body.innerText.length")
# #                 after_items = page.evaluate(
# #     "() => document.querySelectorAll("
# #     "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
# #     " [class*=\"result\"], [class*=\"listing\"], tr').length"
# # )

# #                 if after_items > before_items or after_chars > before_chars + 200:
# #                     new_items_loaded = True
# #                     print(f"[fetch_page] Click #{clicks+1} — items: {before_items}→{after_items}, chars: {before_chars}→{after_chars}")
# #                     break

# #             if new_items_loaded:
# #                 clicks += 1
# #                 consecutive_failures = 0
# #             else:
# #                 consecutive_failures += 1
# #                 print(f"[fetch_page] No new content (failure #{consecutive_failures})")
# #                 if consecutive_failures >= 3:
# #                     break

# #         if clicks == 0:
# #             all_html = [page.content()]
# #             page_num = 2

# #             while page_num <= max_clicks + 1:
# #                 sep = "&" if "?" in url else "?"
# #                 next_url = f"{url}{sep}page={page_num}"
# #                 try:
# #                     resp = page.goto(next_url, timeout=20000, wait_until="networkidle")
# #                 except PlaywrightTimeoutError:
# #                     break
# #                 if page.url == url or (resp and resp.status >= 400):
# #                     break
# #                 page.wait_for_timeout(1500)
# #                 new_html = page.content()
# #                 if new_html == all_html[-1]:
# #                     break
# #                 all_html.append(new_html)
# #                 page_num += 1
# #                 print(f"[fetch_page] Paginated to page {page_num - 1}")

# #             browser.close()
# #             return "\n".join(all_html)

# #         html = page.content()
# #         browser.close()
# #         return html

# def find_load_more_button(page):
#     """
#     Use AI to identify the load-more / pagination button from all visible buttons.
#     Also checks shadow DOM and iframes. Returns (element, frame) or (None, None).
#     """

#     def collect_buttons_from_frame(frame):
#         """Collect visible buttons from a frame including shadow DOM."""
#         try:
#             # Use JavaScript to pierce shadow DOM and collect all button-like elements
#             results = frame.evaluate("""
#                 () => {
#                     const results = [];
                    
#                     function getTextOf(el) {
#                         return (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
#                     }
                    
#                     function collectFrom(root) {
#                         const els = root.querySelectorAll(
#                             'button, [role="button"], a, input[type="button"], input[type="submit"]'
#                         );
#                         els.forEach((el, idx) => {
#                             const text = getTextOf(el);
#                             if (!text || text.length > 120) return;
#                             const rect = el.getBoundingClientRect();
#                             if (rect.width === 0 && rect.height === 0) return;
#                             results.push({ text, idx: results.length });
#                         });
                        
#                         // Pierce shadow roots
#                         root.querySelectorAll('*').forEach(el => {
#                             if (el.shadowRoot) collectFrom(el.shadowRoot);
#                         });
#                     }
                    
#                     collectFrom(document);
#                     return results;
#                 }
#             """)
#             return results
#         except Exception as e:
#             print(f"[find_load_more_button] Frame eval error: {e}")
#             return []

#     def click_button_in_frame(frame, button_text):
#         """Click a button by text in a frame, piercing shadow DOM."""
#         try:
#             frame.evaluate("""
#                 (targetText) => {
#                     function clickIn(root) {
#                         const els = root.querySelectorAll(
#                             'button, [role="button"], a, input[type="button"], input[type="submit"]'
#                         );
#                         for (const el of els) {
#                             const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
#                             if (text.toLowerCase() === targetText.toLowerCase()) {
#                                 el.click();
#                                 return true;
#                             }
#                         }
#                         // Pierce shadow roots
#                         for (const el of root.querySelectorAll('*')) {
#                             if (el.shadowRoot && clickIn(el.shadowRoot)) return true;
#                         }
#                         return false;
#                     }
#                     return clickIn(document);
#                 }
#             """, button_text)
#             return True
#         except Exception as e:
#             print(f"[find_load_more_button] Shadow click failed: {e}")
#             return False

#     # Collect from main frame + all iframes
#     all_buttons = []  # list of (text, frame)
#     frames_to_check = [page.main_frame] + [
#         f for f in page.frames if f != page.main_frame
#     ]

#     for frame in frames_to_check:
#         try:
#             buttons = collect_buttons_from_frame(frame)
#             for b in buttons:
#                 all_buttons.append((b["text"], frame))
#         except Exception:
#             continue

#     if not all_buttons:
#         return None, None

#     button_texts = [b[0] for b in all_buttons]

#     try:
#         prompt = f"""You are analyzing buttons/links on a webpage.
# Which of these buttons/links is used to load more content, show more results, or go to the next page?

# Buttons found:
# {json.dumps(button_texts, indent=2)}

# Reply with ONLY the exact text of the load-more button, or reply with "NONE" if none of them load more content.
# Do not explain. Just the exact text or NONE."""

#         response = client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[{"role": "user", "content": prompt}],
#             temperature=0,
#             max_tokens=50,
#         )

#         answer = response.choices[0].message.content.strip().strip('"').strip("'")
#         print(f"[find_load_more_button] AI picked: '{answer}'")

#         if answer.upper() == "NONE" or not answer:
#             return None, None

#         # Find matching frame
#         for text, frame in all_buttons:
#             if text.strip().lower() == answer.strip().lower():
#                 return answer, frame  # return text + frame so we can JS-click it

#         for text, frame in all_buttons:
#             if answer.lower() in text.lower() or text.lower() in answer.lower():
#                 return answer, frame

#     except Exception as e:
#         print(f"[find_load_more_button] AI detection failed: {e}")

#     return None, None


# def fetch_page(url: str, max_clicks: int = 25) -> str:
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=True,
#             args=["--no-sandbox", "--disable-setuid-sandbox"],
#         )
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
#             viewport={"width": 1280, "height": 800},
#         )
#         page = context.new_page()

#         try:
#             page.goto(url, timeout=30000, wait_until="networkidle")
#         except PlaywrightTimeoutError:
#             pass

#         # Extra wait for JS-heavy pages (Workday, Greenhouse, etc.)
#         page.wait_for_timeout(5000)

#         dismiss_consent_banner(page)
#         page.wait_for_timeout(1500)

#         clicks = 0
#         consecutive_failures = 0
#         cached_button_text = None
#         cached_frame = None

#         while clicks < max_clicks:
#             try:
#                 page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
#             except Exception:
#                 pass
#             page.wait_for_timeout(1500)
#             dismiss_consent_banner(page)

#             try:
#                 page.wait_for_load_state("domcontentloaded", timeout=5000)
#                 before_chars = page.evaluate("document.body.innerText.length")
#                 before_items = page.evaluate(
#                     "() => document.querySelectorAll("
#                     "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                     " [class*=\"result\"], [class*=\"listing\"], tr').length"
#                 )
#             except Exception:
#                 before_chars = 0
#                 before_items = 0

#             # Find or reuse the load-more button
#             if cached_button_text is None:
#                 cached_button_text, cached_frame = find_load_more_button(page)
#                 if cached_button_text:
#                     print(f"[fetch_page] AI identified button: '{cached_button_text}'")

#             if not cached_button_text:
#                 print(f"[fetch_page] No load-more button found. Done at {clicks} clicks.")
#                 break

#             # Click via JS in the correct frame (handles shadow DOM + iframes)
#             clicked = False
#             try:
#                 target_frame = cached_frame or page.main_frame
#                 clicked = target_frame.evaluate("""
#                     (targetText) => {
#                         function clickIn(root) {
#                             const els = root.querySelectorAll(
#                                 'button, [role="button"], a, input[type="button"], input[type="submit"]'
#                             );
#                             for (const el of els) {
#                                 const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
#                                 if (text.toLowerCase() === targetText.toLowerCase()) {
#                                     el.scrollIntoView({behavior: 'smooth', block: 'center'});
#                                     el.click();
#                                     return true;
#                                 }
#                             }
#                             for (const el of root.querySelectorAll('*')) {
#                                 if (el.shadowRoot && clickIn(el.shadowRoot)) return true;
#                             }
#                             return false;
#                         }
#                         return clickIn(document);
#                     }
#                 """, cached_button_text)
#             except Exception as e:
#                 print(f"[fetch_page] JS click failed: {e}")

#             if not clicked:
#                 consecutive_failures += 1
#                 print(f"[fetch_page] Click failed (failure #{consecutive_failures})")
#                 if consecutive_failures >= 3:
#                     break
#                 continue

#             new_items_loaded = False
#             for attempt in range(16):
#                 page.wait_for_timeout(500)
#                 try:
#                     page.wait_for_load_state("networkidle", timeout=1000)
#                 except Exception:
#                     pass

#                 try:
#                     page.wait_for_load_state("domcontentloaded", timeout=3000)
#                     after_chars = page.evaluate("document.body.innerText.length")
#                     after_items = page.evaluate(
#                         "() => document.querySelectorAll("
#                         "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                         " [class*=\"result\"], [class*=\"listing\"], tr').length"
#                     )
#                 except Exception:
#                     after_chars = before_chars
#                     after_items = before_items
#                     continue

#                 if after_items > before_items or after_chars > before_chars + 200:
#                     new_items_loaded = True
#                     print(f"[fetch_page] Click #{clicks+1} — items: {before_items}→{after_items}, chars: {before_chars}→{after_chars}")
#                     break

#             if new_items_loaded:
#                 clicks += 1
#                 consecutive_failures = 0
#             else:
#                 consecutive_failures += 1
#                 print(f"[fetch_page] No new content after click (failure #{consecutive_failures})")
#                 if consecutive_failures >= 3:
#                     break

#         if clicks == 0:
#             all_html = [page.content()]
#             page_num = 2

#             while page_num <= max_clicks + 1:
#                 sep = "&" if "?" in url else "?"
#                 next_url = f"{url}{sep}page={page_num}"
#                 try:
#                     resp = page.goto(next_url, timeout=20000, wait_until="networkidle")
#                 except PlaywrightTimeoutError:
#                     break
#                 if page.url == url or (resp and resp.status >= 400):
#                     break
#                 page.wait_for_timeout(1500)
#                 new_html = page.content()
#                 if new_html == all_html[-1]:
#                     break
#                 all_html.append(new_html)
#                 page_num += 1
#                 print(f"[fetch_page] Paginated to page {page_num - 1}")

#             browser.close()
#             return "\n".join(all_html)

#         html = page.content()
#         browser.close()
#         return html
# # ─────────────────────────────────────────────────────────────────────────────
# # CLEAN TEXT
# # ─────────────────────────────────────────────────────────────────────────────
# # def extract_clean_text(html: str) -> str:
# #     soup = BeautifulSoup(html, "html.parser")

# #     for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
# #         tag.decompose()

# #     text = soup.get_text(separator="\n", strip=True)
# #     lines = [line.strip() for line in text.splitlines() if line.strip()]

# #     return "\n".join(lines)[:80000]

# def extract_clean_text(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")

#     for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
#         tag.decompose()

#     # Inline hrefs so the AI can see them alongside the link text
#     for a in soup.find_all("a", href=True):
#         href = a["href"].strip()
#         if href and not href.startswith(("javascript:", "#", "mailto:")):
#             original = a.get_text(strip=True)
#             a.replace_with(f"{original} [href: {href}]")

#     text = soup.get_text(separator="\n", strip=True)
#     lines = [line.strip() for line in text.splitlines() if line.strip()]

#     return "\n".join(lines)[:80000]

# def extract_with_ai(page_text: str, prompt: str) -> dict:
#     system_prompt = """
# You extract structured data from webpages.

# Return ONLY JSON:
# {
#   "columns": ["title", "link", "state", "city"],
#   "rows": [
#     {"title": "", "link": "", "state": "", "city": ""}
#   ],
#   "summary": "",
#   "total_found": 0
# }
# """

#     CHUNK_SIZE = 80000
#     chunks = [page_text[i:i+CHUNK_SIZE] for i in range(0, len(page_text), CHUNK_SIZE)]

#     all_rows = []
#     all_columns = []
#     summary = ""

#     for i, chunk in enumerate(chunks):
#         print(f"[extract_with_ai] Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
#         try:
#             response = client.chat.completions.create(
#                 model="gpt-4o-mini",
#                 messages=[
#                     {"role": "system", "content": system_prompt},
#                     {"role": "user", "content": f"{prompt}\n\n{chunk}"}
#                 ],
#                 temperature=0.1,
#             )
#             raw = response.choices[0].message.content.strip()
#             raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
#             result = json.loads(raw)

#             if not all_columns and result.get("columns"):
#                 all_columns = result["columns"]
#             all_rows.extend(result.get("rows", []))
#             if not summary and result.get("summary"):
#                 summary = result["summary"]

#         except Exception as e:
#             print(f"[extract_with_ai] Chunk {i+1} failed: {e}")
#             continue

#     seen = set()
#     unique_rows = []
#     for row in all_rows:
#         key = frozenset((k, str(v)) for k, v in row.items())
#         if key not in seen:
#             seen.add(key)
#             unique_rows.append(row)

#     print(f"[extract_with_ai] Total rows after dedup: {len(unique_rows)}")

#     return {
#         "columns": all_columns or ["title", "link", "state", "city"],
#         "rows": unique_rows,
#         "summary": summary,
#         "total_found": len(unique_rows),
#     }

# # ─────────────────────────────────────────────────────────────────────────────
# # AIRTABLE PUSH
# # ─────────────────────────────────────────────────────────────────────────────
# # @app.route("/api/airtable/push", methods=["POST"])
# # def airtable_push():
# #     data = request.get_json()
# #     rows = data.get("rows", [])

# #     if not rows:
# #         return jsonify({"error": "No rows provided"}), 400

# #     if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
# #         return jsonify({"error": "Airtable not configured"}), 500

# #     try:
# #         url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{AIRTABLE_TABLE_NAME}"

# #         headers = {
# #             "Authorization": f"Bearer {AIRTABLE_API_KEY}",
# #             "Content-Type": "application/json"
# #         }

# #         created = []

# #         for row in rows:
# #             payload = {
# #                 "fields": {
# #                     "title": row.get("title", ""),
# #                     "link": row.get("link", ""),
# #                     "state": row.get("state", ""),
# #                     "city": row.get("city", "")
# #                 }
# #             }

# #             res = requests.post(url, headers=headers, json=payload)
# #             created.append(res.json())

# #         return jsonify({
# #             "success": True,
# #             "inserted": len(created)
# #         })

# #     except Exception as e:
# #         return jsonify({"error": str(e)}), 500
# @app.route("/api/airtable/push", methods=["POST"])
# def airtable_push():
#     data = request.get_json()
#     rows = data.get("rows", [])
#     columns = data.get("columns", [])
#     table_name = data.get("table_name", "ScrapedData")

#     if not rows:
#         return jsonify({"error": "No rows provided"}), 400

#     if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
#         return jsonify({"error": "Airtable not configured"}), 500

#     headers = {
#         "Authorization": f"Bearer {AIRTABLE_API_KEY}",
#         "Content-Type": "application/json"
#     }

#     try:
#         # Step 1: Create the table with dynamic fields
#         # First field can't be in the fields array (Airtable auto-creates it as "Name")
#         # So we use the first column as the primary field
#         primary_field = columns[0] if columns else "title"
#         extra_fields = columns[1:] if len(columns) > 1 else []

#         field_definitions = [
#             {"name": col, "type": "singleLineText"}
#             for col in extra_fields
#         ]

#         create_table_res = requests.post(
#             f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
#             headers=headers,
#             json={
#                 "name": table_name,
#                 "fields": [
#                     {"name": primary_field, "type": "singleLineText"},
#                     *field_definitions
#                 ]
#             }
#         )

#         table_data = create_table_res.json()

#         if "error" in table_data:
#             return jsonify({"error": f"Failed to create table: {table_data}"}), 500

#         created_table_id = table_data.get("id")

#         # Step 2: Push rows into the new table
#         # Airtable allows max 10 records per request
#         inserted = 0
#         batch_size = 10

#         for i in range(0, len(rows), batch_size):
#             batch = rows[i:i+batch_size]
#             records = [
#                 {"fields": {col: str(row.get(col, "")) for col in columns}}
#                 for row in batch
#             ]

#             res = requests.post(
#                 f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{created_table_id}",
#                 headers=headers,
#                 json={"records": records}
#             )

#             result = res.json()
#             if "error" in result:
#                 return jsonify({"error": f"Failed to insert rows: {result}"}), 500

#             inserted += len(result.get("records", []))

#         return jsonify({
#             "success": True,
#             "inserted": inserted,
#             "table": table_name
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# # ─────────────────────────────────────────────────────────────────────────────
# # SCRAPE API
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/scrape", methods=["POST"])
# def scrape():
#     data = request.get_json()
#     url = data.get("url", "").strip()
#     prompt = data.get("prompt", "").strip()

#     if not url or not prompt:
#         return jsonify({"error": "URL and prompt required"}), 400

#     if not url.startswith("http"):
#         url = "https://" + url

#     try:
#         html = fetch_page(url)
#         text = extract_clean_text(html)
#         result = extract_with_ai(text, prompt)

#         return jsonify({
#             "success": True,
#             "url": url,
#             "columns": result.get("columns", ["title", "state", "city"]),
#             "rows": result.get("rows", []),
#             "summary": result.get("summary", ""),
#             "total_found": len(result.get("rows", []))
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD CSV
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/csv", methods=["POST"])
# def download_csv():
#     data = request.get_json()
#     columns = data.get("columns", [])
#     rows = data.get("rows", [])

#     output = io.StringIO()
#     writer = csv.DictWriter(output, fieldnames=columns)
#     writer.writeheader()
#     writer.writerows(rows)

#     return send_file(
#         io.BytesIO(output.getvalue().encode()),
#         mimetype="text/csv",
#         as_attachment=True,
#         download_name="data.csv"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD JSON
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/json", methods=["POST"])
# def download_json():
#     data = request.get_json()

#     return send_file(
#         io.BytesIO(json.dumps(data["rows"], indent=2).encode()),
#         mimetype="application/json",
#         as_attachment=True,
#         download_name="data.json"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/health", methods=["GET"])
# def health():
#     return jsonify({"status": "ok"})


# if __name__ == "__main__":
#     print("🚀 Server running on http://localhost:5000")
#     app.run(debug=True, port=5000)

# from flask import Flask, request, jsonify, send_file
# from flask_cors import CORS
# from bs4 import BeautifulSoup
# from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
# import json
# import csv
# import io
# import os
# import re
# import requests
# from openai import OpenAI
# from concurrent.futures import ThreadPoolExecutor, as_completed

# app = Flask(__name__)
# CORS(app)


# # ─────────────────────────────────────────────────────────────────────────────
# # COOKIE / CONSENT BANNER DISMISSAL
# # ─────────────────────────────────────────────────────────────────────────────
# CONSENT_SELECTORS = [
#     "#onetrust-accept-btn-handler",
#     ".onetrust-accept-btn-handler",
#     "button#accept-recommended-btn-handler",
#     "[id*='accept'][id*='cookie']",
#     "[class*='accept'][class*='cookie']",
#     "[id*='cookie-accept']",
#     "[class*='cookie-accept']",
#     "button[aria-label*='Accept']",
#     "button[aria-label*='accept']",
# ]

# CONSENT_BUTTON_TEXTS = [
#     "accept all",
#     "accept all cookies",
#     "accept cookies",
#     "i accept",
#     "allow all",
#     "allow all cookies",
#     "agree and continue",
#     "i agree",
#     "allow cookies",
#     "accept & continue",
#     "accept and continue",
#     "got it",
# ]

# def dismiss_consent_banner(page) -> bool:
#     for selector in CONSENT_SELECTORS:
#         try:
#             el = page.query_selector(selector)
#             if el and el.is_visible():
#                 el.click()
#                 page.wait_for_timeout(1000)
#                 return True
#         except Exception:
#             continue

#     try:
#         buttons = page.query_selector_all("button, a[role='button'], a")
#         for btn in buttons:
#             try:
#                 text = (btn.inner_text() or "").strip().lower()
#                 if any(pat in text for pat in CONSENT_BUTTON_TEXTS):
#                     if btn.is_visible():
#                         btn.click()
#                         page.wait_for_timeout(1000)
#                         return True
#             except Exception:
#                 continue
#     except Exception:
#         pass

#     try:
#         removed = page.evaluate("""
#             () => {
#                 const ids = ['onetrust-consent-sdk', 'onetrust-banner-sdk',
#                              'cookie-banner', 'cookie-consent', 'gdpr-banner',
#                              'consent-banner', 'cc-banner'];
#                 let removed = 0;
#                 ids.forEach(id => {
#                     const el = document.getElementById(id);
#                     if (el) { el.remove(); removed++; }
#                 });
#                 document.querySelectorAll(
#                     '[class*="consent"], [class*="cookie"], [class*="gdpr"], ' +
#                     '[class*="onetrust"], [id*="consent"], [id*="cookie"]'
#                 ).forEach(el => { el.remove(); removed++; });
#                 document.body.style.overflow = 'auto';
#                 return removed;
#             }
#         """)
#         if removed > 0:
#             page.wait_for_timeout(800)
#             return True
#     except Exception as e:
#         print(f"[consent] JS removal failed: {e}")

#     return False

# def find_load_more_button(page):
#     candidates = page.query_selector_all(
#         "button, a[role='button'], a, input[type='button'], input[type='submit'], [role='button']"
#     )

#     button_list = []
#     elements = []

#     for el in candidates:
#         try:
#             if not el.is_visible():
#                 continue
#             text = (el.inner_text() or el.get_attribute("value") or el.get_attribute("aria-label") or "").strip()
#             if not text or len(text) > 100:
#                 continue
#             button_list.append(text)
#             elements.append(el)
#         except Exception:
#             continue

#     if not button_list:
#         return None

#     try:
#         prompt = f"""You are analyzing buttons/links on a webpage.
# Which of these buttons/links is used to load more content, show more results, or go to the next page?

# Buttons found:
# {json.dumps(button_list, indent=2)}

# Reply with ONLY the exact text of the load-more button, or reply with "NONE" if none of them load more content.
# Do not explain. Just the exact text or NONE."""

#         response = client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[{"role": "user", "content": prompt}],
#             temperature=0,
#             max_tokens=50,
#         )

#         answer = response.choices[0].message.content.strip().strip('"').strip("'")

#         if answer.upper() == "NONE" or not answer:
#             return None

#         for i, text in enumerate(button_list):
#             if text.strip().lower() == answer.strip().lower():
#                 return elements[i]

#         for i, text in enumerate(button_list):
#             if answer.lower() in text.lower() or text.lower() in answer.lower():
#                 return elements[i]

#     except Exception as e:
#         print(f"[find_load_more_button] AI detection failed: {e}")

#     return None

# def fetch_page(url: str, max_clicks: int = 25) -> str:
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=True,
#             args=["--no-sandbox", "--disable-setuid-sandbox"],
#         )
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
#             viewport={"width": 1280, "height": 800},
#         )
#         page = context.new_page()

#         try:
#             page.goto(url, timeout=30000, wait_until="networkidle")
#         except PlaywrightTimeoutError:
#             pass
#         page.wait_for_timeout(3000)

#         dismiss_consent_banner(page)
#         page.wait_for_timeout(1500)

#         clicks = 0
#         consecutive_failures = 0
#         cached_button_text = None

#         while clicks < max_clicks:
#             page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
#             page.wait_for_timeout(1500)
#             dismiss_consent_banner(page)

#             before_chars = page.evaluate("document.body.innerText.length")
#             before_items = page.evaluate(
#                 "() => document.querySelectorAll("
#                 "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                 " [class*=\"result\"], [class*=\"listing\"], tr').length"
#             )

#             if cached_button_text is None:
#                 load_more_btn = find_load_more_button(page)
#                 if load_more_btn:
#                     try:
#                         cached_button_text = load_more_btn.inner_text().strip()
#                     except Exception:
#                         pass
#             else:
#                 load_more_btn = None
#                 candidates = page.query_selector_all(
#                     "button, a[role='button'], a, input[type='button'], [role='button']"
#                 )
#                 for el in candidates:
#                     try:
#                         if not el.is_visible():
#                             continue
#                         text = (el.inner_text() or "").strip()
#                         if text.lower() == cached_button_text.lower():
#                             load_more_btn = el
#                             break
#                     except Exception:
#                         continue

#             if not load_more_btn:
#                 break

#             try:
#                 load_more_btn.scroll_into_view_if_needed()
#                 page.wait_for_timeout(300)
#                 try:
#                     load_more_btn.click(timeout=5000)
#                 except Exception:
#                     page.evaluate("(el) => el.click()", load_more_btn)
#             except Exception as e:
#                 consecutive_failures += 1
#                 if consecutive_failures >= 3:
#                     break
#                 continue

#             new_items_loaded = False
#             for attempt in range(16):
#                 page.wait_for_timeout(500)
#                 try:
#                     page.wait_for_load_state("networkidle", timeout=1000)
#                 except Exception:
#                     pass

#                 after_chars = page.evaluate("document.body.innerText.length")
#                 after_items = page.evaluate(
#                     "() => document.querySelectorAll("
#                     "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                     " [class*=\"result\"], [class*=\"listing\"], tr').length"
#                 )

#                 if after_items > before_items or after_chars > before_chars + 200:
#                     new_items_loaded = True
#                     break

#             if new_items_loaded:
#                 clicks += 1
#                 consecutive_failures = 0
#             else:
#                 consecutive_failures += 1
#                 if consecutive_failures >= 3:
#                     break

#         if clicks == 0:
#             all_html = [page.content()]
#             page_num = 2

#             while page_num <= max_clicks + 1:
#                 sep = "&" if "?" in url else "?"
#                 next_url = f"{url}{sep}page={page_num}"
#                 try:
#                     resp = page.goto(next_url, timeout=20000, wait_until="networkidle")
#                 except PlaywrightTimeoutError:
#                     break
#                 if page.url == url or (resp and resp.status >= 400):
#                     break
#                 page.wait_for_timeout(1500)
#                 new_html = page.content()
#                 if new_html == all_html[-1]:
#                     break
#                 all_html.append(new_html)
#                 page_num += 1

#             browser.close()
#             return "\n".join(all_html)

#         html = page.content()
#         browser.close()
#         return html


# # ─────────────────────────────────────────────────────────────────────────────
# # FETCH A SINGLE PAGE (lightweight, for detail pages)
# # ─────────────────────────────────────────────────────────────────────────────
# def fetch_single_page(url: str) -> str:
#     """Fetch a single detail page without pagination/load-more logic."""
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=True,
#             args=["--no-sandbox", "--disable-setuid-sandbox"],
#         )
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
#             viewport={"width": 1280, "height": 800},
#         )
#         page = context.new_page()
#         try:
#             page.goto(url, timeout=25000, wait_until="networkidle")
#         except PlaywrightTimeoutError:
#             try:
#                 page.goto(url, timeout=25000, wait_until="domcontentloaded")
#             except Exception:
#                 pass
#         page.wait_for_timeout(2000)
#         dismiss_consent_banner(page)
#         html = page.content()
#         browser.close()
#         return html


# # ─────────────────────────────────────────────────────────────────────────────
# # CLEAN TEXT
# # ─────────────────────────────────────────────────────────────────────────────
# def extract_clean_text(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")

#     for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
#         tag.decompose()

#     for a in soup.find_all("a", href=True):
#         href = a["href"].strip()
#         if href and not href.startswith(("javascript:", "#", "mailto:")):
#             original = a.get_text(strip=True)
#             a.replace_with(f"{original} [href: {href}]")

#     text = soup.get_text(separator="\n", strip=True)
#     lines = [line.strip() for line in text.splitlines() if line.strip()]

#     return "\n".join(lines)[:80000]


# def extract_with_ai(page_text: str, prompt: str) -> dict:
#     system_prompt = """
# You extract structured data from webpages.

# Return ONLY JSON:
# {
#   "columns": ["title", "link", "state", "city"],
#   "rows": [
#     {"title": "", "link": "", "state": "", "city": ""}
#   ],
#   "summary": "",
#   "total_found": 0
# }
# """

#     CHUNK_SIZE = 80000
#     chunks = [page_text[i:i+CHUNK_SIZE] for i in range(0, len(page_text), CHUNK_SIZE)]

#     all_rows = []
#     all_columns = []
#     summary = ""

#     for i, chunk in enumerate(chunks):
#         print(f"[extract_with_ai] Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
#         try:
#             response = client.chat.completions.create(
#                 model="gpt-4o-mini",
#                 messages=[
#                     {"role": "system", "content": system_prompt},
#                     {"role": "user", "content": f"{prompt}\n\n{chunk}"}
#                 ],
#                 temperature=0.1,
#             )
#             raw = response.choices[0].message.content.strip()
#             raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
#             result = json.loads(raw)

#             if not all_columns and result.get("columns"):
#                 all_columns = result["columns"]
#             all_rows.extend(result.get("rows", []))
#             if not summary and result.get("summary"):
#                 summary = result["summary"]

#         except Exception as e:
#             print(f"[extract_with_ai] Chunk {i+1} failed: {e}")
#             continue

#     seen = set()
#     unique_rows = []
#     for row in all_rows:
#         key = frozenset((k, str(v)) for k, v in row.items())
#         if key not in seen:
#             seen.add(key)
#             unique_rows.append(row)

#     return {
#         "columns": all_columns or ["title", "link", "state", "city"],
#         "rows": unique_rows,
#         "summary": summary,
#         "total_found": len(unique_rows),
#     }


# # ─────────────────────────────────────────────────────────────────────────────
# # DEEP SCRAPE: enrich each row by visiting its link
# # ─────────────────────────────────────────────────────────────────────────────
# def resolve_url(link: str, base_url: str) -> str | None:
#     """Turn relative links into absolute ones."""
#     if not link:
#         return None
#     link = link.strip()
#     if link.startswith("http://") or link.startswith("https://"):
#         return link
#     if link.startswith("//"):
#         scheme = base_url.split("://")[0]
#         return f"{scheme}:{link}"
#     if link.startswith("/"):
#         from urllib.parse import urlparse
#         parsed = urlparse(base_url)
#         return f"{parsed.scheme}://{parsed.netloc}{link}"
#     return None


# def scrape_detail_page(link: str, base_url: str) -> dict:
#     """Fetch a detail page and return all extracted key-value data."""
#     abs_url = resolve_url(link, base_url)
#     if not abs_url:
#         return {}

#     try:
#         html = fetch_single_page(abs_url)
#         text = extract_clean_text(html)

#         system_prompt = """
# You extract ALL useful structured details from a job listing or detail page.

# Return ONLY a flat JSON object with as many relevant fields as you can find.
# Common fields: description, requirements, responsibilities, salary, employment_type,
# experience_level, skills, benefits, application_deadline, company_name, company_size,
# remote_policy, posted_date, etc.

# Return ONLY the JSON object. No markdown, no explanation.
# Example: {"description": "...", "salary": "...", "employment_type": "Full-time"}
# """
#         response = client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": f"Extract all details from this page:\n\n{text[:60000]}"}
#             ],
#             temperature=0.1,
#             max_tokens=2000,
#         )
#         raw = response.choices[0].message.content.strip()
#         raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
#         detail_data = json.loads(raw)
#         print(f"[deep_scrape] Scraped {abs_url}: {list(detail_data.keys())}")
#         return detail_data

#     except Exception as e:
#         print(f"[deep_scrape] Failed for {abs_url}: {e}")
#         return {}


# def deep_scrape_rows(rows: list, columns: list, base_url: str, max_workers: int = 5) -> tuple[list, list]:
#     """
#     For every row that has a 'link' field, fetch the detail page and
#     merge extra fields back into the row. Returns (enriched_rows, all_columns).
#     """
#     # Find which column holds the link
#     link_col = None
#     for col in columns:
#         if col.lower() in ("link", "url", "href", "job_url", "apply_link", "job_link"):
#             link_col = col
#             break

#     if not link_col:
#         print("[deep_scrape] No link column found, skipping deep scrape")
#         return rows, columns

#     print(f"[deep_scrape] Using link column: '{link_col}' for {len(rows)} rows")

#     enriched_rows = list(rows)  # copy
#     extra_columns_set = []

#     def enrich(idx_row):
#         idx, row = idx_row
#         link = row.get(link_col, "")
#         if not link:
#             return idx, {}
#         return idx, scrape_detail_page(link, base_url)

#     with ThreadPoolExecutor(max_workers=max_workers) as executor:
#         futures = {executor.submit(enrich, (i, row)): i for i, row in enumerate(rows)}
#         for future in as_completed(futures):
#             try:
#                 idx, detail = future.result()
#                 if detail:
#                     enriched_rows[idx] = {**enriched_rows[idx], **detail}
#                     for k in detail:
#                         if k not in extra_columns_set and k not in columns:
#                             extra_columns_set.append(k)
#             except Exception as e:
#                 print(f"[deep_scrape] Future error: {e}")

#     all_columns = columns + extra_columns_set
#     return enriched_rows, all_columns


# # ─────────────────────────────────────────────────────────────────────────────
# # AIRTABLE PUSH
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/airtable/push", methods=["POST"])
# def airtable_push():
#     data = request.get_json()
#     rows = data.get("rows", [])
#     columns = data.get("columns", [])
#     table_name = data.get("table_name", "ScrapedData")

#     if not rows:
#         return jsonify({"error": "No rows provided"}), 400

#     if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
#         return jsonify({"error": "Airtable not configured"}), 500

#     headers = {
#         "Authorization": f"Bearer {AIRTABLE_API_KEY}",
#         "Content-Type": "application/json"
#     }

#     try:
#         primary_field = columns[0] if columns else "title"
#         extra_fields = columns[1:] if len(columns) > 1 else []

#         field_definitions = [
#             {"name": col, "type": "singleLineText"}
#             for col in extra_fields
#         ]

#         create_table_res = requests.post(
#             f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
#             headers=headers,
#             json={
#                 "name": table_name,
#                 "fields": [
#                     {"name": primary_field, "type": "singleLineText"},
#                     *field_definitions
#                 ]
#             }
#         )

#         table_data = create_table_res.json()

#         if "error" in table_data:
#             return jsonify({"error": f"Failed to create table: {table_data}"}), 500

#         created_table_id = table_data.get("id")

#         inserted = 0
#         batch_size = 10

#         for i in range(0, len(rows), batch_size):
#             batch = rows[i:i+batch_size]
#             records = [
#                 {"fields": {col: str(row.get(col, "")) for col in columns}}
#                 for row in batch
#             ]

#             res = requests.post(
#                 f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{created_table_id}",
#                 headers=headers,
#                 json={"records": records}
#             )

#             result = res.json()
#             if "error" in result:
#                 return jsonify({"error": f"Failed to insert rows: {result}"}), 500

#             inserted += len(result.get("records", []))

#         return jsonify({
#             "success": True,
#             "inserted": inserted,
#             "table": table_name
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # SCRAPE API
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/scrape", methods=["POST"])
# def scrape():
#     data = request.get_json()
#     url = data.get("url", "").strip()
#     prompt = data.get("prompt", "").strip()
#     deep_scrape = data.get("deep_scrape", False)  # NEW: opt-in flag

#     if not url or not prompt:
#         return jsonify({"error": "URL and prompt required"}), 400

#     if not url.startswith("http"):
#         url = "https://" + url

#     try:
#         html = fetch_page(url)
#         text = extract_clean_text(html)
#         result = extract_with_ai(text, prompt)

#         rows = result.get("rows", [])
#         columns = result.get("columns", ["title", "link", "state", "city"])

#         # ── Deep scrape: visit each row's link page ──
#         if deep_scrape and rows:
#             print(f"[scrape] Deep scrape enabled — enriching {len(rows)} rows...")
#             rows, columns = deep_scrape_rows(rows, columns, base_url=url)
#             print(f"[scrape] Deep scrape done. Total columns: {columns}")

#         return jsonify({
#             "success": True,
#             "url": url,
#             "columns": columns,
#             "rows": rows,
#             "summary": result.get("summary", ""),
#             "total_found": len(rows),
#             "deep_scraped": deep_scrape,
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD CSV
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/csv", methods=["POST"])
# def download_csv():
#     data = request.get_json()
#     columns = data.get("columns", [])
#     rows = data.get("rows", [])

#     output = io.StringIO()
#     writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
#     writer.writeheader()
#     writer.writerows(rows)

#     return send_file(
#         io.BytesIO(output.getvalue().encode()),
#         mimetype="text/csv",
#         as_attachment=True,
#         download_name="data.csv"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD JSON
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/json", methods=["POST"])
# def download_json():
#     data = request.get_json()

#     return send_file(
#         io.BytesIO(json.dumps(data["rows"], indent=2).encode()),
#         mimetype="application/json",
#         as_attachment=True,
#         download_name="data.json"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/health", methods=["GET"])
# def health():
#     return jsonify({"status": "ok"})


# if __name__ == "__main__":
#     print("🚀 Server running on http://localhost:5000")
#     app.run(debug=True, port=5000)



# from flask import Flask, request, jsonify, send_file
# from flask_cors import CORS
# from bs4 import BeautifulSoup
# from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
# import json
# import csv
# import io
# import os
# import re
# import requests
# from openai import OpenAI
# from concurrent.futures import ThreadPoolExecutor, as_completed
# from urllib.parse import urlparse

# app = Flask(__name__)
# CORS(app)


# # ─────────────────────────────────────────────────────────────────────────────
# # COOKIE / CONSENT BANNER DISMISSAL
# # ─────────────────────────────────────────────────────────────────────────────
# CONSENT_SELECTORS = [
#     "#onetrust-accept-btn-handler",
#     ".onetrust-accept-btn-handler",
#     "button#accept-recommended-btn-handler",
#     "[id*='accept'][id*='cookie']",
#     "[class*='accept'][class*='cookie']",
#     "[id*='cookie-accept']",
#     "[class*='cookie-accept']",
#     "button[aria-label*='Accept']",
#     "button[aria-label*='accept']",
# ]

# CONSENT_BUTTON_TEXTS = [
#     "accept all",
#     "accept all cookies",
#     "accept cookies",
#     "i accept",
#     "allow all",
#     "allow all cookies",
#     "agree and continue",
#     "i agree",
#     "allow cookies",
#     "accept & continue",
#     "accept and continue",
#     "got it",
# ]

# def dismiss_consent_banner(page) -> bool:
#     for selector in CONSENT_SELECTORS:
#         try:
#             el = page.query_selector(selector)
#             if el and el.is_visible():
#                 el.click()
#                 page.wait_for_timeout(1000)
#                 return True
#         except Exception:
#             continue

#     try:
#         buttons = page.query_selector_all("button, a[role='button'], a")
#         for btn in buttons:
#             try:
#                 text = (btn.inner_text() or "").strip().lower()
#                 if any(pat in text for pat in CONSENT_BUTTON_TEXTS):
#                     if btn.is_visible():
#                         btn.click()
#                         page.wait_for_timeout(1000)
#                         return True
#             except Exception:
#                 continue
#     except Exception:
#         pass

#     try:
#         removed = page.evaluate("""
#             () => {
#                 const ids = ['onetrust-consent-sdk', 'onetrust-banner-sdk',
#                              'cookie-banner', 'cookie-consent', 'gdpr-banner',
#                              'consent-banner', 'cc-banner'];
#                 let removed = 0;
#                 ids.forEach(id => {
#                     const el = document.getElementById(id);
#                     if (el) { el.remove(); removed++; }
#                 });
#                 document.querySelectorAll(
#                     '[class*="consent"], [class*="cookie"], [class*="gdpr"], ' +
#                     '[class*="onetrust"], [id*="consent"], [id*="cookie"]'
#                 ).forEach(el => { el.remove(); removed++; });
#                 document.body.style.overflow = 'auto';
#                 return removed;
#             }
#         """)
#         if removed > 0:
#             page.wait_for_timeout(800)
#             return True
#     except Exception as e:
#         print(f"[consent] JS removal failed: {e}")

#     return False

# def find_load_more_button(page):
#     candidates = page.query_selector_all(
#         "button, a[role='button'], a, input[type='button'], input[type='submit'], [role='button']"
#     )

#     button_list = []
#     elements = []

#     for el in candidates:
#         try:
#             if not el.is_visible():
#                 continue
#             text = (el.inner_text() or el.get_attribute("value") or el.get_attribute("aria-label") or "").strip()
#             if not text or len(text) > 100:
#                 continue
#             button_list.append(text)
#             elements.append(el)
#         except Exception:
#             continue

#     if not button_list:
#         return None

#     try:
#         prompt = f"""You are analyzing buttons/links on a webpage.
# Which of these buttons/links is used to load more content, show more results, or go to the next page?

# Buttons found:
# {json.dumps(button_list, indent=2)}

# Reply with ONLY the exact text of the load-more button, or reply with "NONE" if none of them load more content.
# Do not explain. Just the exact text or NONE."""

#         response = client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[{"role": "user", "content": prompt}],
#             temperature=0,
#             max_tokens=50,
#         )

#         answer = response.choices[0].message.content.strip().strip('"').strip("'")

#         if answer.upper() == "NONE" or not answer:
#             return None

#         for i, text in enumerate(button_list):
#             if text.strip().lower() == answer.strip().lower():
#                 return elements[i]

#         for i, text in enumerate(button_list):
#             if answer.lower() in text.lower() or text.lower() in answer.lower():
#                 return elements[i]

#     except Exception as e:
#         print(f"[find_load_more_button] AI detection failed: {e}")

#     return None

# def fetch_page(url: str, max_clicks: int = 25) -> str:
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=True,
#             args=["--no-sandbox", "--disable-setuid-sandbox"],
#         )
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
#             viewport={"width": 1280, "height": 800},
#         )
#         page = context.new_page()

#         try:
#             page.goto(url, timeout=30000, wait_until="networkidle")
#         except PlaywrightTimeoutError:
#             pass
#         page.wait_for_timeout(3000)

#         dismiss_consent_banner(page)
#         page.wait_for_timeout(1500)

#         clicks = 0
#         consecutive_failures = 0
#         cached_button_text = None

#         while clicks < max_clicks:
#             page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
#             page.wait_for_timeout(1500)
#             dismiss_consent_banner(page)

#             before_chars = page.evaluate("document.body.innerText.length")
#             before_items = page.evaluate(
#                 "() => document.querySelectorAll("
#                 "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                 " [class*=\"result\"], [class*=\"listing\"], tr').length"
#             )

#             if cached_button_text is None:
#                 load_more_btn = find_load_more_button(page)
#                 if load_more_btn:
#                     try:
#                         cached_button_text = load_more_btn.inner_text().strip()
#                     except Exception:
#                         pass
#             else:
#                 load_more_btn = None
#                 candidates = page.query_selector_all(
#                     "button, a[role='button'], a, input[type='button'], [role='button']"
#                 )
#                 for el in candidates:
#                     try:
#                         if not el.is_visible():
#                             continue
#                         text = (el.inner_text() or "").strip()
#                         if text.lower() == cached_button_text.lower():
#                             load_more_btn = el
#                             break
#                     except Exception:
#                         continue

#             if not load_more_btn:
#                 break

#             try:
#                 load_more_btn.scroll_into_view_if_needed()
#                 page.wait_for_timeout(300)
#                 try:
#                     load_more_btn.click(timeout=5000)
#                 except Exception:
#                     page.evaluate("(el) => el.click()", load_more_btn)
#             except Exception as e:
#                 consecutive_failures += 1
#                 if consecutive_failures >= 3:
#                     break
#                 continue

#             new_items_loaded = False
#             for attempt in range(16):
#                 page.wait_for_timeout(500)
#                 try:
#                     page.wait_for_load_state("networkidle", timeout=1000)
#                 except Exception:
#                     pass

#                 after_chars = page.evaluate("document.body.innerText.length")
#                 after_items = page.evaluate(
#                     "() => document.querySelectorAll("
#                     "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
#                     " [class*=\"result\"], [class*=\"listing\"], tr').length"
#                 )

#                 if after_items > before_items or after_chars > before_chars + 200:
#                     new_items_loaded = True
#                     break

#             if new_items_loaded:
#                 clicks += 1
#                 consecutive_failures = 0
#             else:
#                 consecutive_failures += 1
#                 if consecutive_failures >= 3:
#                     break

#         if clicks == 0:
#             all_html = [page.content()]
#             page_num = 2

#             while page_num <= max_clicks + 1:
#                 sep = "&" if "?" in url else "?"
#                 next_url = f"{url}{sep}page={page_num}"
#                 try:
#                     resp = page.goto(next_url, timeout=20000, wait_until="networkidle")
#                 except PlaywrightTimeoutError:
#                     break
#                 if page.url == url or (resp and resp.status >= 400):
#                     break
#                 page.wait_for_timeout(1500)
#                 new_html = page.content()
#                 if new_html == all_html[-1]:
#                     break
#                 all_html.append(new_html)
#                 page_num += 1

#             browser.close()
#             return "\n".join(all_html)

#         html = page.content()
#         browser.close()
#         return html


# # ─────────────────────────────────────────────────────────────────────────────
# # FETCH A SINGLE PAGE (lightweight, for detail pages)
# # ─────────────────────────────────────────────────────────────────────────────
# def fetch_single_page(url: str) -> str:
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=True,
#             args=["--no-sandbox", "--disable-setuid-sandbox"],
#         )
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/122",
#             viewport={"width": 1280, "height": 800},
#         )
#         page = context.new_page()
#         try:
#             page.goto(url, timeout=25000, wait_until="networkidle")
#         except PlaywrightTimeoutError:
#             try:
#                 page.goto(url, timeout=25000, wait_until="domcontentloaded")
#             except Exception:
#                 pass
#         page.wait_for_timeout(2000)
#         dismiss_consent_banner(page)
#         html = page.content()
#         browser.close()
#         return html


# # ─────────────────────────────────────────────────────────────────────────────
# # CLEAN TEXT
# # ─────────────────────────────────────────────────────────────────────────────
# def extract_clean_text(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")

#     for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
#         tag.decompose()

#     for a in soup.find_all("a", href=True):
#         href = a["href"].strip()
#         if href and not href.startswith(("javascript:", "#", "mailto:")):
#             original = a.get_text(strip=True)
#             a.replace_with(f"{original} [href: {href}]")

#     text = soup.get_text(separator="\n", strip=True)
#     lines = [line.strip() for line in text.splitlines() if line.strip()]

#     return "\n".join(lines)[:400000]


# def extract_with_ai(page_text: str, prompt: str) -> dict:
#     system_prompt = """
# You extract structured data from webpages.

# Return ONLY JSON:
# {
#   "columns": ["title", "link", "state", "city"],
#   "rows": [
#     {"title": "", "link": "", "state": "", "city": ""}
#   ],
#   "summary": "",
#   "total_found": 0
# }
# """

#     CHUNK_SIZE = 60000
#     # CHUNK_SIZE = 80000
#     chunks = [page_text[i:i+CHUNK_SIZE] for i in range(0, len(page_text), CHUNK_SIZE)]

#     all_rows = []
#     all_columns = []
#     summary = ""

#     for i, chunk in enumerate(chunks):
#         print(f"[extract_with_ai] Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
#         try:
#             response = client.chat.completions.create(
#                 model="gpt-4o-mini",
#                 messages=[
#                     {"role": "system", "content": system_prompt},
#                     {"role": "user", "content": f"{prompt}\n\n{chunk}"}
#                 ],
#                 temperature=0.1,
#             )
#             raw = response.choices[0].message.content.strip()
#             raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
#             result = json.loads(raw)

#             if not all_columns and result.get("columns"):
#                 all_columns = result["columns"]
#             all_rows.extend(result.get("rows", []))
#             if not summary and result.get("summary"):
#                 summary = result["summary"]

#         except Exception as e:
#             print(f"[extract_with_ai] Chunk {i+1} failed: {e}")
#             continue

#     seen = set()
#     unique_rows = []
#     for row in all_rows:
#         key = frozenset((k, str(v)) for k, v in row.items())
#         if key not in seen:
#             seen.add(key)
#             unique_rows.append(row)

#     return {
#         "columns": all_columns or ["title", "link", "state", "city"],
#         "rows": unique_rows,
#         "summary": summary,
#         "total_found": len(unique_rows),
#     }


# # ─────────────────────────────────────────────────────────────────────────────
# # DEEP SCRAPE: enrich each row by visiting its link
# # ─────────────────────────────────────────────────────────────────────────────
# def resolve_url(link: str, base_url: str) -> str | None:
#     if not link:
#         return None
#     link = link.strip()
#     if link.startswith("http://") or link.startswith("https://"):
#         return link
#     if link.startswith("//"):
#         scheme = base_url.split("://")[0]
#         return f"{scheme}:{link}"
#     if link.startswith("/"):
#         parsed = urlparse(base_url)
#         return f"{parsed.scheme}://{parsed.netloc}{link}"
#     return None


# def scrape_detail_page(link: str, base_url: str) -> dict:
#     abs_url = resolve_url(link, base_url)
#     if not abs_url:
#         return {}

#     try:
#         html = fetch_single_page(abs_url)
#         text = extract_clean_text(html)

#         system_prompt = """
# You extract ALL useful structured details from a job listing or detail page.

# Return ONLY a flat JSON object with as many relevant fields as you can find.
# Common fields: description, requirements, responsibilities, salary, employment_type,
# experience_level, skills, benefits, application_deadline, company_name, company_size,
# remote_policy, posted_date, etc.

# Return ONLY the JSON object. No markdown, no explanation.
# Example: {"description": "...", "salary": "...", "employment_type": "Full-time"}
# """
#         response = client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": f"Extract all details from this page:\n\n{text[:60000]}"}
#             ],
#             temperature=0.1,
#             max_tokens=2000,
#         )
#         raw = response.choices[0].message.content.strip()
#         raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
#         detail_data = json.loads(raw)
#         print(f"[deep_scrape] Scraped {abs_url}: {list(detail_data.keys())}")
#         return detail_data

#     except Exception as e:
#         print(f"[deep_scrape] Failed for {abs_url}: {e}")
#         return {}


# def deep_scrape_rows(rows: list, columns: list, base_url: str, max_workers: int = 5) -> tuple[list, list]:
#     link_col = None
#     for col in columns:
#         if col.lower() in ("link", "url", "href", "job_url", "apply_link", "job_link"):
#             link_col = col
#             break

#     if not link_col:
#         print("[deep_scrape] No link column found, skipping deep scrape")
#         return rows, columns

#     print(f"[deep_scrape] Using link column: '{link_col}' for {len(rows)} rows")

#     enriched_rows = list(rows)
#     extra_columns_set = []

#     def enrich(idx_row):
#         idx, row = idx_row
#         link = row.get(link_col, "")
#         if not link:
#             return idx, {}
#         return idx, scrape_detail_page(link, base_url)

#     with ThreadPoolExecutor(max_workers=max_workers) as executor:
#         futures = {executor.submit(enrich, (i, row)): i for i, row in enumerate(rows)}
#         for future in as_completed(futures):
#             try:
#                 idx, detail = future.result()
#                 if detail:
#                     enriched_rows[idx] = {**enriched_rows[idx], **detail}
#                     for k in detail:
#                         if k not in extra_columns_set and k not in columns:
#                             extra_columns_set.append(k)
#             except Exception as e:
#                 print(f"[deep_scrape] Future error: {e}")

#     all_columns = columns + extra_columns_set
#     return enriched_rows, all_columns


# # ─────────────────────────────────────────────────────────────────────────────
# # AIRTABLE HELPERS
# # ─────────────────────────────────────────────────────────────────────────────
# def airtable_headers():
#     return {
#         "Authorization": f"Bearer {AIRTABLE_API_KEY}",
#         "Content-Type": "application/json",
#     }


# def normalize_domain(domain: str) -> str:
#     """Ensure domain has https:// prefix."""
#     domain = domain.strip()
#     if not domain:
#         return ""
#     if domain.startswith("http://") or domain.startswith("https://"):
#         return domain
#     return "https://" + domain


# # def fetch_domains_from_airtable() -> list[dict]:
# #     """
# #     Fetch all records from 'Live Client Websites & Jobs' table.
# #     Returns list of dicts: [{"record_id": "...", "domain": "...", "name": "..."}]
# #     """
# #     url = f"https://api.airtable.com/v0/{AIRTABLE_SOURCE_BASE_ID}/{requests.utils.quote(AIRTABLE_SOURCE_TABLE)}"
# #     headers = airtable_headers()
# #     records = []
# #     offset = None

# #     while True:
# #         params = {"pageSize": 100}
# #         if offset:
# #             params["offset"] = offset

# #         res = requests.get(url, headers=headers, params=params)
# #         data = res.json()

# #         if "error" in data:
# #             raise Exception(f"Airtable fetch error: {data}")

# #         for rec in data.get("records", []):
# #             fields = rec.get("fields", {})
# #             domain_raw = fields.get(AIRTABLE_DOMAIN_FIELD, "")
# #             if domain_raw:
# #                 records.append({
# #                     "record_id": rec["id"],
# #                     "domain": normalize_domain(str(domain_raw)),
# #                     "name": fields.get("Company Salesforce Name", domain_raw),  # ← updated
# #                 })

# #         offset = data.get("offset")
# #         if not offset:
# #             break

# #     return records

# def fetch_domains_from_airtable() -> list[dict]:
#     url = f"https://api.airtable.com/v0/{AIRTABLE_SOURCE_BASE_ID}/{requests.utils.quote(AIRTABLE_SOURCE_TABLE)}"
#     headers = airtable_headers()
#     records = []
#     offset = None

#     while True:
#         params = {
#             "pageSize": 100,
#             "sort[0][field]": "Company Name",
#             "sort[0][direction]": "asc",
#         }
#         if offset:
#             params["offset"] = offset

#         res = requests.get(url, headers=headers, params=params)
#         data = res.json()

#         if "error" in data:
#             raise Exception(f"Airtable fetch error: {data}")

#         for rec in data.get("records", []):
#             fields = rec.get("fields", {})
#             domain_raw = fields.get(AIRTABLE_DOMAIN_FIELD, "")
#             if domain_raw:
#                 records.append({
#                     "record_id": rec["id"],
#                     "domain": normalize_domain(str(domain_raw)),
#                     "name": fields.get("Company Name", domain_raw),
#                 })

#         offset = data.get("offset")
#         if not offset:
#             break

#     return records

# # def push_jobs_to_airtable_table(rows: list, columns: list, company_name: str, domain: str) -> dict:
# #     """
# #     Push scraped job rows into the JobListings table.
# #     Adds 'company_name' and 'source_domain' columns automatically.
# #     """
# #     headers = airtable_headers()

# #     # Enrich every row with company metadata
# #     enriched_columns = ["company_name", "source_domain"] + [
# #         c for c in columns if c not in ("company_name", "source_domain")
# #     ]
# #     enriched_rows = [
# #         {"company_name": str(company_name), "source_domain": domain, **row}
# #         for row in rows
# #     ]

# #     inserted = 0
# #     batch_size = 10

# #     for i in range(0, len(enriched_rows), batch_size):
# #         batch = enriched_rows[i:i + batch_size]
# #         records = [
# #             {"fields": {col: str(row.get(col, "")) for col in enriched_columns if row.get(col) not in (None, "")}}
# #             for row in batch
# #         ]

# #         res = requests.post(
# #             f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{requests.utils.quote(AIRTABLE_TABLE_NAME)}",
# #             headers=headers,
# #             json={"records": records},
# #         )
# #         result = res.json()

# #         if "error" in result:
# #             print(f"[airtable_push] Batch error: {result}")
# #         else:
# #             inserted += len(result.get("records", []))

# #     return {"inserted": inserted, "company": company_name, "domain": domain}

# def push_jobs_to_airtable_table(rows: list, columns: list, company_name: str, domain: str) -> dict:
#     headers = airtable_headers()

#     # Sanitize table name (Airtable has limits)
#     table_name = company_name[:50].strip()

#     # Step 1: Create a new table for this company
#     all_columns = ["source_domain"] + [c for c in columns if c != "source_domain"]

#     field_definitions = [{"name": col, "type": "singleLineText"} for col in all_columns[1:]]

#     create_res = requests.post(
#         f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
#         headers=headers,
#         json={
#             "name": table_name,
#             "fields": [
#                 {"name": all_columns[0], "type": "singleLineText"},
#                 *field_definitions,
#             ],
#         },
#     )
#     create_data = create_res.json()

#     if "error" in create_data:
#         # Table might already exist — try to find it by name
#         tables_res = requests.get(
#             f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
#             headers=headers,
#         )
#         table_id = None
#         for t in tables_res.json().get("tables", []):
#             if t["name"] == table_name:
#                 table_id = t["id"]
#                 break
#         if not table_id:
#             print(f"[airtable_push] Could not create or find table: {create_data}")
#             return {"inserted": 0, "company": company_name, "domain": domain}
#     else:
#         table_id = create_data["id"]

#     # Step 2: Insert rows
#     enriched_rows = [{"source_domain": domain, **row} for row in rows]
#     inserted = 0
#     batch_size = 10

#     for i in range(0, len(enriched_rows), batch_size):
#         batch = enriched_rows[i:i + batch_size]
#         records = [
#             {"fields": {col: str(row.get(col, "")) for col in all_columns if row.get(col) not in (None, "")}}
#             for row in batch
#         ]

#         res = requests.post(
#             f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{table_id}",
#             headers=headers,
#             json={"records": records},
#         )
#         result = res.json()

#         if "error" in result:
#             print(f"[airtable_push] Batch error: {result}")
#         else:
#             inserted += len(result.get("records", []))

#     print(f"[airtable_push] Inserted {inserted} rows into table '{table_name}'")
#     return {"inserted": inserted, "company": company_name, "domain": domain}

# # ─────────────────────────────────────────────────────────────────────────────
# # NEW: SCRAPE FROM AIRTABLE DOMAINS
# # ─────────────────────────────────────────────────────────────────────────────
# DEFAULT_JOB_PROMPT = (
#     "Extract all job listings from this page. "
#     "For each job extract: title, link, location, department, employment_type, salary (if shown). "
#     "If no jobs page is found, return an empty rows array."
# )

# JOB_PAGE_SUFFIXES = [
#     "/careers",
#     "/jobs",
#     "/careers/jobs",
#     "/work-with-us",
#     "/join-us",
#     "/join-our-team",
#     "/openings",
#     "",  # try root last
# ]


# def find_jobs_url(domain: str) -> str:
#     """
#     Try common careers-page suffixes and return the first that loads (status < 400).
#     Falls back to the root domain.
#     """
#     for suffix in JOB_PAGE_SUFFIXES:
#         candidate = domain.rstrip("/") + suffix
#         try:
#             r = requests.head(candidate, timeout=8, allow_redirects=True,
#                               headers={"User-Agent": "Mozilla/5.0"})
#             if r.status_code < 400:
#                 print(f"[find_jobs_url] Found: {candidate} ({r.status_code})")
#                 return candidate
#         except Exception:
#             continue
#     return domain  # fallback


# @app.route("/api/scrape-from-airtable", methods=["POST"])
# def scrape_from_airtable():
#     """
#     1. Pull all domains from 'Websites & Jobs' / 'jobPostingUrl'.
#     2. For each domain, find the careers/jobs page.
#     3. Scrape job listings.
#     4. Push results into the JobListings Airtable table.
#     5. Stream back a progress summary as JSON.
#     """
#     body = request.get_json() or {}
#     custom_prompt = body.get("prompt", DEFAULT_JOB_PROMPT).strip() or DEFAULT_JOB_PROMPT
#     deep_scrape = body.get("deep_scrape", False)
#     limit = body.get("limit", None)  # optional: only process first N domains

#     try:
#         domain_records = fetch_domains_from_airtable()
#     except Exception as e:
#         return jsonify({"error": f"Failed to fetch domains from Airtable: {str(e)}"}), 500

#     if not domain_records:
#         return jsonify({"error": "No domains found in Airtable source table"}), 404

#     if limit:
#         domain_records = domain_records[:int(limit)]

#     print(f"[scrape-from-airtable] Processing {len(domain_records)} domains...")

#     results = []

#     for rec in domain_records:
#         domain = rec["domain"]
#         company_name = rec["name"]
#         print(f"\n[scrape-from-airtable] ▶ {company_name} — {domain}")

#         entry = {
#             "company": company_name,
#             "domain": domain,
#             "jobs_url": None,
#             "jobs_found": 0,
#             "inserted": 0,
#             "error": None,
#         }

#         try:
#             # Step 1: Discover jobs page
#             jobs_url = find_jobs_url(domain)
#             entry["jobs_url"] = jobs_url

#             # Step 2: Scrape the page
#             html = fetch_page(jobs_url)
#             text = extract_clean_text(html)
#             scraped = extract_with_ai(text, custom_prompt)

#             rows = scraped.get("rows", [])
#             columns = scraped.get("columns", ["title", "link"])

#             # Step 3: Optional deep scrape
#             if deep_scrape and rows:
#                 rows, columns = deep_scrape_rows(rows, columns, base_url=jobs_url)

#             entry["jobs_found"] = len(rows)

#             # Step 4: Push to JobListings table
#             if rows:
#                 push_result = push_jobs_to_airtable_table(rows, columns, company_name, domain)
#                 entry["inserted"] = push_result["inserted"]
#             else:
#                 print(f"[scrape-from-airtable] No jobs found for {company_name}")

#         except Exception as e:
#             entry["error"] = str(e)
#             print(f"[scrape-from-airtable] Error for {company_name}: {e}")

#         results.append(entry)

#     total_jobs = sum(r["jobs_found"] for r in results)
#     total_inserted = sum(r["inserted"] for r in results)
#     errors = [r for r in results if r["error"]]

#     return jsonify({
#         "success": True,
#         "domains_processed": len(domain_records),
#         "total_jobs_found": total_jobs,
#         "total_inserted": total_inserted,
#         "errors_count": len(errors),
#         "results": results,
#     })


# # ─────────────────────────────────────────────────────────────────────────────
# # NEW: GET DOMAINS PREVIEW
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/airtable/domains", methods=["GET"])
# def get_domains():
#     """Preview the domains that will be scraped."""
#     try:
#         records = fetch_domains_from_airtable()
#         return jsonify({"success": True, "domains": records, "count": len(records)})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # AIRTABLE PUSH (manual, from UI table)
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/airtable/push", methods=["POST"])
# def airtable_push():
#     data = request.get_json()
#     rows = data.get("rows", [])
#     columns = data.get("columns", [])
#     table_name = data.get("table_name", "ScrapedData")

#     if not rows:
#         return jsonify({"error": "No rows provided"}), 400

#     if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
#         return jsonify({"error": "Airtable not configured"}), 500

#     headers = airtable_headers()

#     try:
#         primary_field = columns[0] if columns else "title"
#         extra_fields = columns[1:] if len(columns) > 1 else []

#         field_definitions = [
#             {"name": col, "type": "singleLineText"}
#             for col in extra_fields
#         ]

#         create_table_res = requests.post(
#             f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
#             headers=headers,
#             json={
#                 "name": table_name,
#                 "fields": [
#                     {"name": primary_field, "type": "singleLineText"},
#                     *field_definitions
#                 ]
#             }
#         )

#         table_data = create_table_res.json()

#         if "error" in table_data:
#             return jsonify({"error": f"Failed to create table: {table_data}"}), 500

#         created_table_id = table_data.get("id")
#         inserted = 0
#         batch_size = 10

#         for i in range(0, len(rows), batch_size):
#             batch = rows[i:i + batch_size]
#             records = [
#                 {"fields": {col: str(row.get(col, "")) for col in columns}}
#                 for row in batch
#             ]

#             res = requests.post(
#                 f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{created_table_id}",
#                 headers=headers,
#                 json={"records": records}
#             )

#             result = res.json()
#             if "error" in result:
#                 return jsonify({"error": f"Failed to insert rows: {result}"}), 500

#             inserted += len(result.get("records", []))

#         return jsonify({"success": True, "inserted": inserted, "table": table_name})

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # SCRAPE API (manual URL)
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/scrape", methods=["POST"])
# def scrape():
#     data = request.get_json()
#     url = data.get("url", "").strip()
#     prompt = data.get("prompt", "").strip()
#     deep_scrape = data.get("deep_scrape", False)

#     if not url or not prompt:
#         return jsonify({"error": "URL and prompt required"}), 400

#     if not url.startswith("http"):
#         url = "https://" + url

#     try:
#         html = fetch_page(url)
#         text = extract_clean_text(html)
#         result = extract_with_ai(text, prompt)

#         rows = result.get("rows", [])
#         columns = result.get("columns", ["title", "link", "state", "city"])

#         if deep_scrape and rows:
#             print(f"[scrape] Deep scrape enabled — enriching {len(rows)} rows...")
#             rows, columns = deep_scrape_rows(rows, columns, base_url=url)
#             print(f"[scrape] Deep scrape done. Total columns: {columns}")

#         return jsonify({
#             "success": True,
#             "url": url,
#             "columns": columns,
#             "rows": rows,
#             "summary": result.get("summary", ""),
#             "total_found": len(rows),
#             "deep_scraped": deep_scrape,
#         })

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD CSV
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/csv", methods=["POST"])
# def download_csv():
#     data = request.get_json()
#     columns = data.get("columns", [])
#     rows = data.get("rows", [])

#     output = io.StringIO()
#     writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
#     writer.writeheader()
#     writer.writerows(rows)

#     return send_file(
#         io.BytesIO(output.getvalue().encode()),
#         mimetype="text/csv",
#         as_attachment=True,
#         download_name="data.csv"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# # DOWNLOAD JSON
# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/download/json", methods=["POST"])
# def download_json():
#     data = request.get_json()

#     return send_file(
#         io.BytesIO(json.dumps(data["rows"], indent=2).encode()),
#         mimetype="application/json",
#         as_attachment=True,
#         download_name="data.json"
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# @app.route("/api/health", methods=["GET"])
# def health():
#     return jsonify({"status": "ok"})


# if __name__ == "__main__":
#     print("🚀 Server running on http://localhost:5000")
#     app.run(debug=True, port=5000)




from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import json
import csv
import io
import os
import re
import requests
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)


client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
 
# ─── Airtable Config ─────────────────────────────────────────────────────────
AIRTABLE_API_KEY        = os.environ["AIRTABLE_API_KEY"]
AIRTABLE_BASE_ID        = os.environ["AIRTABLE_BASE_ID"]
AIRTABLE_TABLE_NAME     = os.environ["AIRTABLE_TABLE_NAME"]
AIRTABLE_SOURCE_BASE_ID = os.environ["AIRTABLE_SOURCE_BASE_ID"]
AIRTABLE_SOURCE_TABLE   = os.environ["AIRTABLE_SOURCE_TABLE"]
AIRTABLE_DOMAIN_FIELD   = os.environ["AIRTABLE_DOMAIN_FIELD"]
AIRTABLE_ERROR_BASE_ID  = os.environ["AIRTABLE_ERROR_BASE_ID"]
AIRTABLE_ERROR_TABLE    = os.environ["AIRTABLE_ERROR_TABLE"]


# ─────────────────────────────────────────────────────────────────────────────
# COOKIE / CONSENT BANNER DISMISSAL
# ─────────────────────────────────────────────────────────────────────────────
CONSENT_SELECTORS = [
    "#onetrust-accept-btn-handler",
    ".onetrust-accept-btn-handler",
    "button#accept-recommended-btn-handler",
    "[id*='accept'][id*='cookie']",
    "[class*='accept'][class*='cookie']",
    "[id*='cookie-accept']",
    "[class*='cookie-accept']",
    "button[aria-label*='Accept']",
    "button[aria-label*='accept']",
]

CONSENT_BUTTON_TEXTS = [
    "accept all",
    "accept all cookies",
    "accept cookies",
    "i accept",
    "allow all",
    "allow all cookies",
    "agree and continue",
    "i agree",
    "allow cookies",
    "accept & continue",
    "accept and continue",
    "got it",
]


def dismiss_consent_banner(page) -> bool:
    for selector in CONSENT_SELECTORS:
        try:
            el = page.query_selector(selector)
            if el and el.is_visible():
                el.click()
                page.wait_for_timeout(1000)
                return True
        except Exception:
            continue

    try:
        buttons = page.query_selector_all("button, a[role='button'], a")
        for btn in buttons:
            try:
                text = (btn.inner_text() or "").strip().lower()
                if any(pat in text for pat in CONSENT_BUTTON_TEXTS):
                    if btn.is_visible():
                        btn.click()
                        page.wait_for_timeout(1000)
                        return True
            except Exception:
                continue
    except Exception:
        pass

    try:
        removed = page.evaluate("""
            () => {
                const ids = ['onetrust-consent-sdk', 'onetrust-banner-sdk',
                             'cookie-banner', 'cookie-consent', 'gdpr-banner',
                             'consent-banner', 'cc-banner'];
                let removed = 0;
                ids.forEach(id => {
                    const el = document.getElementById(id);
                    if (el) { el.remove(); removed++; }
                });
                document.querySelectorAll(
                    '[class*="consent"], [class*="cookie"], [class*="gdpr"], ' +
                    '[class*="onetrust"], [id*="consent"], [id*="cookie"]'
                ).forEach(el => { el.remove(); removed++; });
                document.body.style.overflow = 'auto';
                return removed;
            }
        """)
        if removed > 0:
            page.wait_for_timeout(800)
            return True
    except Exception as e:
        print(f"[consent] JS removal failed: {e}")

    return False


# ─────────────────────────────────────────────────────────────────────────────
# LOAD MORE BUTTON — pierces shadow DOM + iframes
# Returns (button_text, frame) or (None, None)
# ─────────────────────────────────────────────────────────────────────────────
# def find_load_more_button(page):
#     def collect_buttons_from_frame(frame):
#         """Collect visible buttons including those inside shadow DOM."""
#         try:
#             return frame.evaluate("""
#                 () => {
#                     const results = [];
#                     function getText(el) {
#                         return (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
#                     }
#                     function collectFrom(root) {
#                         const els = root.querySelectorAll(
#                             'button, [role="button"], a, input[type="button"], input[type="submit"]'
#                         );
#                         els.forEach(el => {
#                             const text = getText(el);
#                             if (!text || text.length > 120) return;
#                             const rect = el.getBoundingClientRect();
#                             if (rect.width === 0 && rect.height === 0) return;
#                             results.push({ text });
#                         });
#                         // Pierce shadow roots
#                         root.querySelectorAll('*').forEach(el => {
#                             if (el.shadowRoot) collectFrom(el.shadowRoot);
#                         });
#                     }
#                     collectFrom(document);
#                     return results;
#                 }
#             """)
#         except Exception as e:
#             print(f"[find_load_more_button] Frame eval error: {e}")
#             return []

#     # Collect from main frame + all iframes
#     all_buttons = []  # list of (text, frame)
#     frames_to_check = [page.main_frame] + [f for f in page.frames if f != page.main_frame]

#     for frame in frames_to_check:
#         try:
#             buttons = collect_buttons_from_frame(frame)
#             for b in buttons:
#                 all_buttons.append((b["text"], frame))
#         except Exception:
#             continue

#     if not all_buttons:
#         return None, None

#     button_texts = [b[0] for b in all_buttons]

# #     try:
# #         prompt = f"""You are analyzing buttons/links on a webpage.
# # Which of these buttons/links is used to load more content, show more results, or go to the next page?

# # Buttons found:
# # {json.dumps(button_texts, indent=2)}

# # Reply with ONLY the exact text of the load-more button, or reply with "NONE" if none of them load more content.
# # Do not explain. Just the exact text or NONE."""

# try:
#         prompt = f"""You are analyzing buttons/links on a job listings webpage.
# Your task is to find a button that loads MORE JOB LISTINGS into the current page.

# Buttons found:
# {json.dumps(button_texts, indent=2)}

# ONLY select a button if it clearly does ONE of these things:
# - Loads more job listings (e.g. "Load More", "Show More Jobs", "View More Positions")
# - Goes to the next page of job results (e.g. "Next", "Next Page", "Next →")
# - Expands the job list (e.g. "See All Jobs", "Show All Openings")

# DO NOT select:
# - Navigation/header links (e.g. "Home", "About", "Contact", "Login")
# - Search or filter controls (e.g. "Search", "Filter", "Sort", "Apply Filters")
# - Form submit buttons unrelated to pagination (e.g. "Subscribe", "Sign Up", "Apply Now")
# - Cookie/consent buttons (e.g. "Accept", "Got It")
# - Social media links or share buttons
# - Any button that is clearly part of a site header, footer, or sidebar navigation

# Reply with ONLY the exact text of the load-more/next-page button, or reply with "NONE" if no such button exists.
# Do not explain. Just the exact text or NONE."""


#         response = client.chat.completions.create(
#             model="gpt-4o",
#             # model="gpt-4o-mini",
#             messages=[{"role": "user", "content": prompt}],
#             temperature=0,
#             max_tokens=50,
#             seed=42 
#         )

#         answer = response.choices[0].message.content.strip().strip('"').strip("'")
#         print(f"[find_load_more_button] AI picked: '{answer}'")

#         if answer.upper() == "NONE" or not answer:
#             return None, None

#         for text, frame in all_buttons:
#             if text.strip().lower() == answer.strip().lower():
#                 return text, frame
#                 # return answer, frame

#         for text, frame in all_buttons:
#             if answer.lower() in text.lower() or text.lower() in answer.lower():
#                 return answer, frame

#     except Exception as e:
#         print(f"[find_load_more_button] AI detection failed: {e}")

#     return None, None

def find_load_more_button(page):
    def collect_buttons_from_frame(frame):
        """Collect visible buttons including those inside shadow DOM."""
        try:
            return frame.evaluate("""
                () => {
                    const results = [];
                    function getText(el) {
                        return (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
                    }
                    function collectFrom(root) {
                        const els = root.querySelectorAll(
                            'button, [role="button"], a, input[type="button"], input[type="submit"]'
                        );
                        els.forEach(el => {
                            const text = getText(el);
                            if (!text || text.length > 120) return;
                            const rect = el.getBoundingClientRect();
                            if (rect.width === 0 && rect.height === 0) return;
                            results.push({ text });
                        });
                        // Pierce shadow roots
                        root.querySelectorAll('*').forEach(el => {
                            if (el.shadowRoot) collectFrom(el.shadowRoot);
                        });
                    }
                    collectFrom(document);
                    return results;
                }
            """)
        except Exception as e:
            print(f"[find_load_more_button] Frame eval error: {e}")
            return []

    # Collect from main frame + all iframes
    all_buttons = []  # list of (text, frame)
    frames_to_check = [page.main_frame] + [f for f in page.frames if f != page.main_frame]

    for frame in frames_to_check:
        try:
            buttons = collect_buttons_from_frame(frame)
            for b in buttons:
                all_buttons.append((b["text"], frame))
        except Exception:
            continue

    if not all_buttons:
        return None, None

    button_texts = [b[0] for b in all_buttons]

    try:
        prompt = f"""You are analyzing buttons/links on a job listings webpage.
Your task is to find a button that loads MORE JOB LISTINGS into the current page.

Buttons found:
{json.dumps(button_texts, indent=2)}

ONLY select a button if it clearly does ONE of these things:
- Loads more job listings (e.g. "Load More", "Show More Jobs", "View More Positions")
- Goes to the next page of job results (e.g. "Next", "Next Page", "Next →")
- Expands the job list (e.g. "See All Jobs", "Show All Openings")

DO NOT select:
- Navigation/header links (e.g. "Home", "About", "Contact", "Login")
- Search or filter controls (e.g. "Search", "Filter", "Sort", "Apply Filters")
- Form submit buttons unrelated to pagination (e.g. "Subscribe", "Sign Up", "Apply Now")
- Cookie/consent buttons (e.g. "Accept", "Got It")
- Social media links or share buttons
- Any button that is clearly part of a site header, footer, or sidebar navigation

Reply with ONLY the exact text of the load-more/next-page button, or reply with "NONE" if no such button exists.
Do not explain. Just the exact text or NONE."""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=50,
            seed=42
        )

        answer = response.choices[0].message.content.strip().strip('"').strip("'")
        print(f"[find_load_more_button] AI picked: '{answer}'")

        if answer.upper() == "NONE" or not answer:
            return None, None

        for text, frame in all_buttons:
            if text.strip().lower() == answer.strip().lower():
                return text, frame

        for text, frame in all_buttons:
            if answer.lower() in text.lower() or text.lower() in answer.lower():
                return answer, frame

    except Exception as e:
        print(f"[find_load_more_button] AI detection failed: {e}")

    return None, None

def click_button_by_text(frame, button_text: str) -> bool:
    """Click a button by text inside a frame, piercing shadow DOM."""
    try:
        result = frame.evaluate("""
            (targetText) => {
                function clickIn(root) {
                    const els = root.querySelectorAll(
                        'button, [role="button"], a, input[type="button"], input[type="submit"]'
                    );
                    for (const el of els) {
                        const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
                        if (text.toLowerCase() === targetText.toLowerCase()) {
                            el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            el.click();
                            return true;
                        }
                    }
                    for (const el of root.querySelectorAll('*')) {
                        if (el.shadowRoot && clickIn(el.shadowRoot)) return true;
                    }
                    return false;
                }
                return clickIn(document);
            }
        """, button_text)
        return bool(result)
    except Exception as e:
        print(f"[click_button_by_text] Failed: {e}")
        return False


def make_stealth_context(p):
    """
    Create a browser context that looks like a real user.
    Bypasses most bot-detection fingerprinting.
    """
    browser = p.chromium.launch(
        headless=True,
        args=[
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-infobars",
        ],
    )
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        viewport={"width": 1440, "height": 900},
        locale="en-US",
        timezone_id="America/New_York",
        extra_http_headers={
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "sec-ch-ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "Upgrade-Insecure-Requests": "1",
        },
    )
    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
                { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
                { name: 'Native Client', filename: 'internal-nacl-plugin' },
            ],
        });
        Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
        window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
        Object.defineProperty(screen, 'width', { get: () => 1440 });
        Object.defineProperty(screen, 'height', { get: () => 900 });
    """)
    return browser, context


def fetch_page(url: str, max_clicks: int = 25) -> str:
    with sync_playwright() as p:
        browser, context = make_stealth_context(p)
        page = context.new_page()

        try:
            page.goto(url, timeout=30000, wait_until="networkidle")
        except PlaywrightTimeoutError:
            pass

        page.wait_for_timeout(5000)

        # ── Diagnostic: check if we're being blocked ──────────────────────
        body_len = 0
        try:
            body_len = page.evaluate("document.body.innerText.length")
            body_snippet = page.evaluate("document.body.innerText.slice(0, 200)")
            print(f"[fetch_page] Body length after load: {body_len}")
            print(f"[fetch_page] Body snippet: {repr(body_snippet)}")
        except Exception:
            pass

        # If page is suspiciously short (bot block / empty), wait longer and retry once
        if body_len < 500:
            print(f"[fetch_page] ⚠️ Page looks blocked or empty ({body_len} chars). Waiting 8s and retrying...")
            page.wait_for_timeout(8000)
            try:
                body_len = page.evaluate("document.body.innerText.length")
                print(f"[fetch_page] Body length after extra wait: {body_len}")
            except Exception:
                pass

            # Still blocked — try reloading with a slight delay to mimic human
            if body_len < 500:
                print(f"[fetch_page] Still blocked. Attempting reload...")
                try:
                    page.reload(timeout=20000, wait_until="domcontentloaded")
                    page.wait_for_timeout(5000)
                    body_len = page.evaluate("document.body.innerText.length")
                    print(f"[fetch_page] Body length after reload: {body_len}")
                except Exception as e:
                    print(f"[fetch_page] Reload failed: {e}")
        # ─────────────────────────────────────────────────────────────────

        dismiss_consent_banner(page)
        page.wait_for_timeout(1500)

        clicks = 0
        consecutive_failures = 0
        cached_button_text = None
        cached_frame = None
        # 

        while clicks < max_clicks:
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            except Exception:
                pass
            page.wait_for_timeout(1500)
            dismiss_consent_banner(page)

            try:
                page.wait_for_load_state("domcontentloaded", timeout=5000)
                before_chars = page.evaluate("document.body.innerText.length")
                before_items = page.evaluate(
                    "() => document.querySelectorAll("
                    "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
                    " [class*=\"result\"], [class*=\"listing\"], tr').length"
                )
            except Exception:
                before_chars = 0
                before_items = 0

            if cached_button_text is None:
                cached_button_text, cached_frame = find_load_more_button(page)
                if cached_button_text:
                    print(f"[fetch_page] AI identified button: '{cached_button_text}'")

            if not cached_button_text:
                print(f"[fetch_page] No load-more button found. Done at {clicks} clicks.")
                break

            target_frame = cached_frame or page.main_frame
            clicked = click_button_by_text(target_frame, cached_button_text)

            if not clicked:
                consecutive_failures += 1
                print(f"[fetch_page] Click failed (failure #{consecutive_failures})")
                if consecutive_failures >= 3:
                    break
                continue

            new_items_loaded = False
            for attempt in range(16):
                page.wait_for_timeout(500)
                try:
                    page.wait_for_load_state("networkidle", timeout=1000)
                except Exception:
                    pass

                try:
                    page.wait_for_load_state("domcontentloaded", timeout=3000)
                    after_chars = page.evaluate("document.body.innerText.length")
                    after_items = page.evaluate(
                        "() => document.querySelectorAll("
                        "'li, article, [class*=\"job\"], [class*=\"card\"], [class*=\"item\"],"
                        " [class*=\"result\"], [class*=\"listing\"], tr').length"
                    )
                except Exception:
                    after_chars = before_chars
                    after_items = before_items
                    continue

                if after_items > before_items or after_chars > before_chars + 200:
                    new_items_loaded = True
                    print(f"[fetch_page] Click #{clicks+1} — items: {before_items}→{after_items}, chars: {before_chars}→{after_chars}")
                    break

            if new_items_loaded:
                clicks += 1
                consecutive_failures = 0
            else:
                consecutive_failures += 1
                print(f"[fetch_page] No new content after click (failure #{consecutive_failures})")
                if consecutive_failures >= 3:
                    break

        if clicks == 0:
            all_html = [page.content()]
            page_num = 2

            while page_num <= max_clicks + 1:
                sep = "&" if "?" in url else "?"
                next_url = f"{url}{sep}page={page_num}"
                try:
                    resp = page.goto(next_url, timeout=20000, wait_until="networkidle")
                except PlaywrightTimeoutError:
                    break
                if page.url == url or (resp and resp.status >= 400):
                    break
                page.wait_for_timeout(1500)
                new_html = page.content()
                if new_html == all_html[-1]:
                    break
                all_html.append(new_html)
                page_num += 1
                print(f"[fetch_page] Paginated to page {page_num - 1}")

            browser.close()
            return "\n".join(all_html)

        html = page.content()
        browser.close()
        return html

def fetch_single_page(url: str) -> str:
    with sync_playwright() as p:
        browser, context = make_stealth_context(p)
        page = context.new_page()
        try:
            page.goto(url, timeout=25000, wait_until="networkidle")
        except PlaywrightTimeoutError:
            try:
                page.goto(url, timeout=25000, wait_until="domcontentloaded")
            except Exception:
                pass
        page.wait_for_timeout(2000)
        dismiss_consent_banner(page)
        html = page.content()
        browser.close()
        return html

# ─────────────────────────────────────────────────────────────────────────────
# CLEAN TEXT
# ─────────────────────────────────────────────────────────────────────────────
def extract_clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href and not href.startswith(("javascript:", "#", "mailto:")):
            original = a.get_text(strip=True)
            a.replace_with(f"{original} [href: {href}]")

    text = soup.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # No hard truncation — chunking in extract_with_ai handles large pages
    return "\n".join(lines)


def extract_with_ai(page_text: str, prompt: str) -> dict:
    system_prompt = """
You extract structured data from webpages.

Return ONLY JSON:
{
  "columns": ["title", "link", "state", "city"],
  "rows": [
    {"title": "", "link": "", "state": "", "city": ""}
  ],
  "summary": "",
  "total_found": 0
}
"""

    CHUNK_SIZE = 60000
    chunks = [page_text[i:i + CHUNK_SIZE] for i in range(0, len(page_text), CHUNK_SIZE)]

    all_rows = []
    all_columns = []
    summary = ""

    for i, chunk in enumerate(chunks):
        print(f"[extract_with_ai] Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"{prompt}\n\n{chunk}"}
                ],
                temperature=0.1,
            )
            raw = response.choices[0].message.content.strip()
            raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
            result = json.loads(raw)

            if not all_columns and result.get("columns"):
                all_columns = result["columns"]
            all_rows.extend(result.get("rows", []))
            if not summary and result.get("summary"):
                summary = result["summary"]

        except Exception as e:
            print(f"[extract_with_ai] Chunk {i+1} failed: {e}")
            continue

    # Deduplicate by title + link (smarter than full-row hash)
    seen = set()
    unique_rows = []
    for row in all_rows:
        title = str(row.get("title", row.get("Title", ""))).strip().lower()
        link = str(row.get("link", row.get("Link", ""))).strip().lower()
        key = (title, link) if (title or link) else frozenset((k, str(v)) for k, v in row.items())
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    print(f"[extract_with_ai] Total unique rows: {len(unique_rows)}")

    return {
        "columns": all_columns or ["title", "link", "state", "city"],
        "rows": unique_rows,
        "summary": summary,
        "total_found": len(unique_rows),
    }


# ─────────────────────────────────────────────────────────────────────────────
# DEEP SCRAPE: enrich each row by visiting its link
# ─────────────────────────────────────────────────────────────────────────────
def resolve_url(link: str, base_url: str) -> str | None:
    if not link:
        return None
    link = link.strip()
    if link.startswith("http://") or link.startswith("https://"):
        return link
    if link.startswith("//"):
        scheme = base_url.split("://")[0]
        return f"{scheme}:{link}"
    if link.startswith("/"):
        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}{link}"
    return None

def scrape_detail_page(link: str, base_url: str, retries: int = 2) -> dict:
    abs_url = resolve_url(link, base_url)
    if not abs_url:
        return {}

    system_prompt = """
You extract ALL useful structured details from a job listing or detail page.

Return ONLY a flat JSON object with as many relevant fields as you can find.
Common fields: description, requirements, responsibilities, salary, employment_type,
experience_level, skills, benefits, application_deadline, company_name, company_size,
remote_policy, posted_date, etc.

Return ONLY the JSON object. No markdown, no explanation.
Example: {"description": "...", "salary": "...", "employment_type": "Full-time"}
"""

    for attempt in range(retries + 1):
        try:
            html = fetch_single_page(abs_url)
            text = extract_clean_text(html)

            if not text.strip():
                print(f"[deep_scrape] Empty page for {abs_url}, attempt {attempt+1}")
                if attempt < retries:
                    time.sleep(2)
                    continue
                return {}

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Extract all details from this page:\n\n{text[:60000]}"}
                ],
                temperature=0.1,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content.strip()
            raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
            detail_data = json.loads(raw)
            print(f"[deep_scrape] ✓ {abs_url}: {list(detail_data.keys())}")
            return detail_data

        except Exception as e:
            print(f"[deep_scrape] Attempt {attempt+1} failed for {abs_url}: {e}")
            if attempt < retries:
                time.sleep(2 * (attempt + 1))  # back-off: 2s, 4s
            continue

    print(f"[deep_scrape] All attempts failed for {abs_url}")
    return {}


def deep_scrape_rows(rows: list, columns: list, base_url: str, max_workers: int = 3) -> tuple[list, list]:
    """
    Enrich each row by visiting its detail page.
    max_workers=3 avoids overwhelming the target site and causing timeouts.
    """
    link_col = None
    for col in columns:
        if col.lower() in ("link", "url", "href", "job_url", "apply_link", "job_link"):
            link_col = col
            break

    if not link_col:
        print("[deep_scrape] No link column found, skipping deep scrape")
        return rows, columns

    print(f"[deep_scrape] Using link column: '{link_col}' for {len(rows)} rows with {max_workers} workers")

    enriched_rows = list(rows)
    extra_columns_set = []
    success_count = 0
    fail_count = 0

    def enrich(idx_row):
        idx, row = idx_row
        link = row.get(link_col, "")
        if not link:
            return idx, {}
        return idx, scrape_detail_page(link, base_url)

    # Process in batches to avoid memory and connection buildup
    BATCH_SIZE = 20
    for batch_start in range(0, len(rows), BATCH_SIZE):
        batch = list(enumerate(rows[batch_start:batch_start + BATCH_SIZE], start=batch_start))
        print(f"[deep_scrape] Batch {batch_start // BATCH_SIZE + 1}: rows {batch_start+1}–{batch_start+len(batch)}")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(enrich, item): item[0] for item in batch}
            for future in as_completed(futures):
                try:
                    idx, detail = future.result(timeout=60)
                    if detail:
                        enriched_rows[idx] = {**enriched_rows[idx], **detail}
                        for k in detail:
                            if k not in extra_columns_set and k not in columns:
                                extra_columns_set.append(k)
                        success_count += 1
                    else:
                        fail_count += 1
                except Exception as e:
                    fail_count += 1
                    print(f"[deep_scrape] Future error: {e}")

        # Small pause between batches to be polite to the server
        if batch_start + BATCH_SIZE < len(rows):
            time.sleep(1)

    print(f"[deep_scrape] Done. Success: {success_count}, Failed: {fail_count}, Total: {len(rows)}")

    all_columns = columns + extra_columns_set
    return enriched_rows, all_columns
# ─────────────────────────────────────────────────────────────────────────────
# AIRTABLE HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def airtable_headers():
    return {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json",
    }


    # ─────────────────────────────────────────────────────────────────────────────
# ERROR LOGGING TO AIRTABLE
# ─────────────────────────────────────────────────────────────────────────────

def log_error_to_airtable(domain: str, error: str):
    """Push a scraping error to the Errors table in the 'Websites & Jobs Error' base."""
    pkt = timezone(timedelta(hours=5))
    now = datetime.now(pkt)
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json",
    }
    url = (
        f"https://api.airtable.com/v0/{AIRTABLE_ERROR_BASE_ID}/"
        f"{requests.utils.quote(AIRTABLE_ERROR_TABLE)}"
    )
    payload = {
        "records": [
            {
                "fields": {
                    "domain name": domain,
                    "error": str(error)[:10000],
                    "date": now.strftime("%Y-%m-%d"),
                    "time": now.strftime("%H:%M:%S"),
                }
            }
        ]
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        result = res.json()
        if "error" in result:
            print(f"[log_error] Airtable rejected error log: {result}")
        else:
            print(f"[log_error] ✓ Error logged for {domain}")
    except Exception as e:
        print(f"[log_error] Could not log error to Airtable: {e}")

def normalize_domain(domain: str) -> str:
    domain = domain.strip()
    if not domain:
        return ""
    if domain.startswith("http://") or domain.startswith("https://"):
        return domain
    return "https://" + domain


def fetch_domains_from_airtable() -> list[dict]:
    url = f"https://api.airtable.com/v0/{AIRTABLE_SOURCE_BASE_ID}/{requests.utils.quote(AIRTABLE_SOURCE_TABLE)}"
    headers = airtable_headers()
    records = []
    offset = None

    while True:
        params = {
            "pageSize": 100,
            "sort[0][field]": "Company Name",
            "sort[0][direction]": "asc",
        }
        if offset:
            params["offset"] = offset

        res = requests.get(url, headers=headers, params=params)
        data = res.json()

        if "error" in data:
            raise Exception(f"Airtable fetch error: {data}")

        for rec in data.get("records", []):
            fields = rec.get("fields", {})
            domain_raw = fields.get(AIRTABLE_DOMAIN_FIELD, "")
            if domain_raw:
                records.append({
                    "record_id": rec["id"],
                    "domain": normalize_domain(str(domain_raw)),
                    "name": fields.get("Company Name", domain_raw),
                })

        offset = data.get("offset")
        if not offset:
            break

    return records


def ensure_airtable_fields(table_id: str, existing_field_names: set, new_columns: list, headers: dict):
    """Add any columns to Airtable table that don't exist yet."""
    for col in new_columns:
        if col in existing_field_names:
            continue
        try:
            res = requests.post(
                f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables/{table_id}/fields",
                headers=headers,
                json={"name": col, "type": "singleLineText"},
            )
            result = res.json()
            if "error" not in result:
                existing_field_names.add(col)
                print(f"[airtable_push] Added new field: '{col}'")
            else:
                print(f"[airtable_push] Could not add field '{col}': {result}")
        except Exception as e:
            print(f"[airtable_push] Field creation error for '{col}': {e}")


def push_jobs_to_airtable_table(rows: list, columns: list, company_name: str, domain: str) -> dict:
    headers = airtable_headers()
    table_name = company_name[:50].strip()

    # Collect ALL unique columns across all rows (deep scrape adds extra fields per row)
    all_column_set = list(dict.fromkeys(["source_domain"] + [c for c in columns if c != "source_domain"]))
    for row in rows:
        for k in row.keys():
            if k not in all_column_set:
                all_column_set.append(k)

    # Step 1: Create table with all known columns upfront
    field_definitions = [{"name": col, "type": "singleLineText"} for col in all_column_set[1:]]

    create_res = requests.post(
        f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
        headers=headers,
        json={
            "name": table_name,
            "fields": [
                {"name": all_column_set[0], "type": "singleLineText"},
                *field_definitions,
            ],
        },
    )
    create_data = create_res.json()

    if "error" in create_data:
        # Table exists — find it and get existing fields
        tables_res = requests.get(
            f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
            headers=headers,
        )
        table_id = None
        existing_fields = set()
        for t in tables_res.json().get("tables", []):
            if t["name"] == table_name:
                table_id = t["id"]
                existing_fields = {f["name"] for f in t.get("fields", [])}
                break
        if not table_id:
            print(f"[airtable_push] Could not create or find table: {create_data}")
            return {"inserted": 0, "company": company_name, "domain": domain}

        # Add any missing fields dynamically
        ensure_airtable_fields(table_id, existing_fields, all_column_set, headers)
    else:
        table_id = create_data["id"]
        existing_fields = set(all_column_set)

    # Step 2: Insert rows, skipping any fields not in the table
    enriched_rows = [{"source_domain": domain, **row} for row in rows]
    inserted = 0
    skipped_batches = 0
    batch_size = 10

    for i in range(0, len(enriched_rows), batch_size):
        batch = enriched_rows[i:i + batch_size]

        # Only include fields that exist in the table
        records = []
        for row in batch:
            fields = {}
            for col, val in row.items():
                if col in existing_fields and val not in (None, ""):
                    fields[col] = str(val)
            if fields:
                records.append({"fields": fields})

        if not records:
            continue

        res = requests.post(
            f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{table_id}",
            headers=headers,
            json={"records": records},
        )
        result = res.json()

        if "error" in result:
            # On unknown field error, retry after adding the missing field
            err_msg = result.get("error", {}).get("message", "")
            if "UNKNOWN_FIELD_NAME" in result.get("error", {}).get("type", ""):
                # Extract field name from error and add it
                import re as _re
                match = _re.search(r'"([^"]+)"$', err_msg)
                if match:
                    missing_field = match.group(1)
                    ensure_airtable_fields(table_id, existing_fields, [missing_field], headers)
                    # Retry this batch once
                    res2 = requests.post(
                        f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{table_id}",
                        headers=headers,
                        json={"records": records},
                    )
                    result2 = res2.json()
                    if "error" not in result2:
                        inserted += len(result2.get("records", []))
                        continue
            skipped_batches += 1
            print(f"[airtable_push] Batch error: {result}")
        else:
            inserted += len(result.get("records", []))

    if skipped_batches:
        print(f"[airtable_push] ⚠️ {skipped_batches} batches skipped due to errors")
    print(f"[airtable_push] Inserted {inserted} rows into table '{table_name}'")
    return {"inserted": inserted, "company": company_name, "domain": domain}

# ─────────────────────────────────────────────────────────────────────────────
# SCRAPE FROM AIRTABLE DOMAINS
# ─────────────────────────────────────────────────────────────────────────────
DEFAULT_JOB_PROMPT = (
    "Extract all job listings from this page. "
    "For each job extract: title, link, location, department, employment_type, salary (if shown). "
    "If no jobs page is found, return an empty rows array."
)

JOB_PAGE_SUFFIXES = [
    "/careers",
    "/jobs",
    "/careers/jobs",
    "/work-with-us",
    "/join-us",
    "/join-our-team",
    "/openings",
    "",
]


def find_jobs_url(domain: str) -> str:
    for suffix in JOB_PAGE_SUFFIXES:
        candidate = domain.rstrip("/") + suffix
        try:
            r = requests.head(candidate, timeout=8, allow_redirects=True,
                              headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code < 400:
                print(f"[find_jobs_url] Found: {candidate} ({r.status_code})")
                return candidate
        except Exception:
            continue
    return domain


@app.route("/api/scrape-from-airtable", methods=["POST"])
def scrape_from_airtable():
    body = request.get_json() or {}
    custom_prompt = body.get("prompt", DEFAULT_JOB_PROMPT).strip() or DEFAULT_JOB_PROMPT
    deep_scrape = body.get("deep_scrape", False)
    limit = body.get("limit", None)

    try:
        domain_records = fetch_domains_from_airtable()
    except Exception as e:
        return jsonify({"error": f"Failed to fetch domains from Airtable: {str(e)}"}), 500

    if not domain_records:
        return jsonify({"error": "No domains found in Airtable source table"}), 404

    if limit:
        domain_records = domain_records[:int(limit)]

    print(f"[scrape-from-airtable] Processing {len(domain_records)} domains...")
    results = []

    for rec in domain_records:
        domain = rec["domain"]
        company_name = rec["name"]
        print(f"\n[scrape-from-airtable] ▶ {company_name} — {domain}")

        entry = {
            "company": company_name,
            "domain": domain,
            "jobs_url": None,
            "jobs_found": 0,
            "inserted": 0,
            "error": None,
        }

        try:
            jobs_url = find_jobs_url(domain)
            entry["jobs_url"] = jobs_url

            html = fetch_page(jobs_url)
            text = extract_clean_text(html)
            scraped = extract_with_ai(text, custom_prompt)

            rows = scraped.get("rows", [])
            columns = scraped.get("columns", ["title", "link"])

            if deep_scrape and rows:
                rows, columns = deep_scrape_rows(rows, columns, base_url=jobs_url)

            entry["jobs_found"] = len(rows)

            if rows:
                push_result = push_jobs_to_airtable_table(rows, columns, company_name, domain)
                entry["inserted"] = push_result["inserted"]
            else:
                print(f"[scrape-from-airtable] No jobs found for {company_name}")

        except Exception as e:
            entry["error"] = str(e)
            print(f"[scrape-from-airtable] Error for {company_name}: {e}")
            log_error_to_airtable(domain, str(e))

        results.append(entry)

    total_jobs = sum(r["jobs_found"] for r in results)
    total_inserted = sum(r["inserted"] for r in results)
    errors = [r for r in results if r["error"]]

    return jsonify({
        "success": True,
        "domains_processed": len(domain_records),
        "total_jobs_found": total_jobs,
        "total_inserted": total_inserted,
        "errors_count": len(errors),
        "results": results,
    })


# ─────────────────────────────────────────────────────────────────────────────
# GET DOMAINS PREVIEW
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/airtable/domains", methods=["GET"])
def get_domains():
    try:
        records = fetch_domains_from_airtable()
        return jsonify({"success": True, "domains": records, "count": len(records)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# AIRTABLE PUSH (manual, from UI table)
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/airtable/push", methods=["POST"])
def airtable_push():
    data = request.get_json()
    rows = data.get("rows", [])
    columns = data.get("columns", [])
    table_name = data.get("table_name", "ScrapedData")

    if not rows:
        return jsonify({"error": "No rows provided"}), 400

    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        return jsonify({"error": "Airtable not configured"}), 500

    headers = airtable_headers()

    try:
        primary_field = columns[0] if columns else "title"
        extra_fields = columns[1:] if len(columns) > 1 else []

        field_definitions = [
            {"name": col, "type": "singleLineText"}
            for col in extra_fields
        ]

        create_table_res = requests.post(
            f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
            headers=headers,
            json={
                "name": table_name,
                "fields": [
                    {"name": primary_field, "type": "singleLineText"},
                    *field_definitions
                ]
            }
        )

        table_data = create_table_res.json()

        if "error" in table_data:
            return jsonify({"error": f"Failed to create table: {table_data}"}), 500

        created_table_id = table_data.get("id")
        inserted = 0
        batch_size = 10

        for i in range(0, len(rows), batch_size):
            batch = rows[i:i + batch_size]
            records = [
                {"fields": {col: str(row.get(col, "")) for col in columns}}
                for row in batch
            ]

            res = requests.post(
                f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{created_table_id}",
                headers=headers,
                json={"records": records}
            )

            result = res.json()
            if "error" in result:
                return jsonify({"error": f"Failed to insert rows: {result}"}), 500

            inserted += len(result.get("records", []))

        return jsonify({"success": True, "inserted": inserted, "table": table_name})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# SCRAPE API (manual URL)
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/scrape", methods=["POST"])
def scrape():
    data = request.get_json()
    url = data.get("url", "").strip()
    prompt = data.get("prompt", "").strip()
    deep_scrape = data.get("deep_scrape", False)

    if not url or not prompt:
        return jsonify({"error": "URL and prompt required"}), 400

    if not url.startswith("http"):
        url = "https://" + url

    try:
        html = fetch_page(url)
        text = extract_clean_text(html)
        result = extract_with_ai(text, prompt)

        rows = result.get("rows", [])
        columns = result.get("columns", ["title", "link", "state", "city"])

        if deep_scrape and rows:
            print(f"[scrape] Deep scrape enabled — enriching {len(rows)} rows...")
            rows, columns = deep_scrape_rows(rows, columns, base_url=url)
            print(f"[scrape] Deep scrape done. Total columns: {columns}")

        return jsonify({
            "success": True,
            "url": url,
            "columns": columns,
            "rows": rows,
            "summary": result.get("summary", ""),
            "total_found": len(rows),
            "deep_scraped": deep_scrape,
        })

    except Exception as e:
        log_error_to_airtable(url, str(e))       
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# DOWNLOAD CSV
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/download/csv", methods=["POST"])
def download_csv():
    data = request.get_json()
    columns = data.get("columns", [])
    rows = data.get("rows", [])

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name="data.csv"
    )


# ─────────────────────────────────────────────────────────────────────────────
# DOWNLOAD JSON
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/download/json", methods=["POST"])
def download_json():
    data = request.get_json()

    return send_file(
        io.BytesIO(json.dumps(data["rows"], indent=2).encode()),
        mimetype="application/json",
        as_attachment=True,
        download_name="data.json"
    )


# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("🚀 Server running on http://localhost:5000")
    app.run(debug=True, port=5000)
    # app.run(host="0.0.0.0", port=5001, debug=True)