"""Run layout smoke checks in a real browser. Use screenshots and product-specific QA as well."""
import argparse
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, Error

def launch(p):
    errors=[]
    for options in ({'channel':'chrome'},{},{'channel':'msedge'}):
        try: return p.chromium.launch(headless=True,**options)
        except Error as e: errors.append(str(e).splitlines()[0])
    raise RuntimeError('No usable Chrome/Chromium/Edge. '+str(errors))

def read_css(sources,selector):
    """Read explicit top-level declarations. Do not attach or execute project styles."""
    with sync_playwright() as p:
        browser=launch(p)
        page=browser.new_page()
        page.route('**/*',lambda route: route.abort())
        values=page.evaluate("""([sources,selector])=>{
          const entries=new Map()
          for(const text of sources){
            const sheet=new CSSStyleSheet()
            sheet.replaceSync(text)
            for(const rule of sheet.cssRules){
              if(rule.selectorText!==selector)continue
              for(const k of rule.style)if(k.startsWith('--'))entries.set(k,rule.style.getPropertyValue(k).trim())
            }
          }
          return Object.fromEntries(entries)
        }""",[sources,selector])
        browser.close()
        return values

def check_samples(page):
    """The rendered scale may collapse multiple IDs, but must still expose each one."""
    return page.evaluate("""()=>{
      const d=JSON.parse(document.querySelector('#model').textContent)
      const problems=[]
      const all=(selector)=>Array.from(document.querySelectorAll(selector))
      const unique=(name,items)=>{
        if(new Set(items).size!==items.length)problems.push('Duplicate '+name+' samples')
      }
      unique('overview colors',all('#summary .strip button').map(b=>b.style.backgroundColor))
      for(const [group,selector] of Object.entries({color:'#palette',radius:'#radius',space:'#space',shadow:'#shadow',motion:'#motion'})){
        const cards=all(selector+' [data-sample]')
        const tokens=Object.entries(d.tokens).filter(([,t])=>t[0]===group).map(([key])=>key)
        if(!cards.length&&!tokens.length)continue
        const steps=cards.map(b=>b.dataset.sample)
        unique(group,steps)
        const small=all('#summary [data-scale="'+group+'"] [data-sample]').map(b=>b.dataset.sample)
        unique('overview '+group,small)
        if(small.some(s=>!steps.includes(s)))problems.push('Unknown overview sample '+group)
        const shown=all(selector+' [data-token]').map(b=>b.dataset.token)
        if(JSON.stringify(shown.sort())!==JSON.stringify(tokens.sort()))problems.push('Missing or repeated IDs in '+group)
      }
      if(all('#summary [data-scale=space] button').some(b=>/letter[-_. ]?spacing|word[-_. ]?spacing/i.test(b.dataset.token)))problems.push('Typography leaked into spacing')
      return problems
    }""")

def check_target(browser,url,width,folder,errors):
    page=browser.new_page(viewport={'width':width,'height':900},has_touch=width<600)
    page.set_default_timeout(4000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.on('requestfailed',lambda r:errors.append(r.url[:100]+' failed') if r.resource_type in ('script','stylesheet','font','image') else None)
    page.goto(url,wait_until='load',timeout=20000)
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(250)
    info=page.evaluate("""()=>({
      width:innerWidth,content:document.documentElement.scrollWidth,
      title:document.title, height:document.body.scrollHeight,
      missing:[...document.querySelectorAll('a[href^="#"]')].map(a=>a.hash.slice(1)).filter(k=>k&&!document.getElementById(decodeURIComponent(k))),
      unlabeled: [...document.querySelectorAll('button:not([inert])')].filter(b=>b.offsetWidth&&!b.innerText.trim()&&!b.getAttribute('aria-label')&&!b.getAttribute('aria-labelledby')&&!b.title&&!b.querySelector('img[alt],svg title')).length,
      body:document.body.innerText.trim().length
    })""")
    print(json.dumps(info,ensure_ascii=False))
    if info['content']>width+1 or info['missing'] or info['body']<15:
        errors.append('Layout, anchor or empty-page failure at '+str(width))
    def shot(name):
        if folder: page.screenshot(path=str(folder/(str(width)+'-'+name+'.png')))
    shot('overview')
    if page.locator('[data-showcase="design-system-page"]').count():
        page.locator('#nav a').nth(1).click()
        shot('foundations')
        count=page.evaluate("Object.keys(JSON.parse(document.querySelector('#model').textContent).tokens).length")
        for i in range(page.locator('#theme option').count() or 1):
            if page.locator('#theme').is_visible():
                page.select_option('#theme',index=i)
            if page.locator('[data-sample]').count():
                errors.extend(check_samples(page))
            if page.locator('[data-invalid]').count(): errors.append('Unresolved specimen values: '+str(page.locator('[data-invalid]').all_inner_texts()[:6]))
            print('contrast flags',page.locator('[data-contrast-flag]').all_inner_texts())
            with page.expect_download() as download:
                page.click('#export')
            exported=json.loads(download.value.path().read_text('utf-8'))
            expected=page.evaluate("""()=>{
              const d=JSON.parse(document.querySelector('#model').textContent)
              const t=d.themes?.[document.querySelector('#theme').selectedIndex-1]
              return Object.fromEntries(Object.entries(d.tokens).map(([k,[group,raw]])=>[k,
                {group,raw:t?.values[k]??raw,value:(t?.resolved||d.resolved)[k]}]))
            }""")
            if exported['tokens']!=expected:
                errors.append('Export differs from current theme')
        page.fill('#query','___non_matching_token_2315')
        if page.locator('#listing tr').count(): errors.append('Filter did not empty index')
        page.fill('#query','')
        if page.locator('#listing tr').count()!=count: errors.append('Missing entries in index')
        page.click('#nav a[href="#components"]')
        shot('states')
        page.click('#try')
        page.keyboard.press('Escape')
        if page.locator('dialog[open]').count(): errors.append('Dialog did not close')
        page.click('#nav a[href="#scene"]')
        shot('scene')
        page.fill('#filter','___no_match_2315')
        if page.locator('#choices button').count(): errors.append('Unexpected search result')
        page.fill('#filter','')
        page.locator('#choices button').last.click()
        page.click('#execute')
        page.wait_for_selector('#result:not(:empty)')
    page.close()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('page')
    ap.add_argument('--screens',type=Path)
    ap.add_argument('--widths',type=int,nargs='+',default=[1440,390])
    args=ap.parse_args()
    url=args.page if args.page.startswith(('https://','http://','file:')) else Path(args.page).resolve(strict=True).as_uri()
    if args.screens: args.screens.mkdir(parents=True,exist_ok=True)
    errors=[]
    with sync_playwright() as p:
        browser=launch(p)
        for width in args.widths: check_target(browser,url,width,args.screens,errors)
        browser.close()
    if errors: sys.exit('\n'.join(sorted(set(errors))))
    print('Smoke checks passed. Inspect screenshots and run the project journey separately.')

if __name__=='__main__': main()
