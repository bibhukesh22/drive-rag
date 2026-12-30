// Optional end-to-end check. Requires Playwright and Chrome.
const { chromium } = require('playwright')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
 for(const width of [1280,390]){
 const page=await browser.newPage({viewport:{width,height:840}})
 page.setDefaultTimeout(30000)
 await page.goto(process.env.APP_URL || 'http://127.0.0.1:8765/')
 await page.click('#sync')
 await page.waitForSelector('text=6 indexed',{state:'visible'})
 await page.click('text=refunds.txt')
 await page.fill('form input','What is our refund policy?')
 await page.click('form button')
 await page.waitForSelector('article:has-text("14 days")')
 await page.click('summary')
 if(await page.evaluate(()=>document.body.scrollWidth>innerWidth))throw Error('Overflow')
 console.log(width,await page.innerText('details'))
 await page.fill('form input','How many days of annual leave do employees get?')
 await page.click('form button')
 await page.waitForSelector('article:has-text("Clear the filter")')
 await page.click('#clear')
 for(const prefix of ['', '- ']){
 await page.fill('form input',prefix+'How many days of annual leave do employees get?')
 await page.click('form button')
 await page.waitForSelector('form button:enabled')
 if(!(await page.locator('article').last().innerText()).includes('20 days'))throw Error('Leave failed')
 if(await page.locator('summary').last().innerText()!=='leave.txt')throw Error('Citation failed')
 }
 await page.close()
 }
 }finally{await browser.close()}
})()
