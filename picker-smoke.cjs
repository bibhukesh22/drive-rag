// Browser test with simulated consent and Drive responses. Never sends real tokens.
const {chromium}=require('playwright')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
 const page=await browser.newPage({viewport:{width:390,height:844}})
 page.setDefaultTimeout(8000)
 await page.route('https://accounts.google.com/gsi/client',route=>route.fulfill({contentType:'application/javascript',body:"window.google={accounts:{oauth2:{initTokenClient:o=>({requestAccessToken:()=>o.callback({access_token:'mock'})})}}}"}))
 await page.route('https://www.googleapis.com/drive/v3/files**',route=>route.fulfill({json:{files:[{id:'abc',name:'Policy.pdf',mimeType:'application/pdf'}]}}))
 await page.route('**/sync-drive',route=>{
 const req=route.request()
 if(req.headers().authorization!=='Bearer mock'||req.postDataJSON().ids.join()!=='abc')throw Error('Selection mismatch')
 return route.fulfill({json:{invalid:[],empty:[]}})
 })
 await page.goto('http://localhost:8000/')
 await page.click('#connect')
 if(await page.isVisible('#client'))await page.fill('#client','test.apps.googleusercontent.com')
 await page.click('#connect')
 await page.check('input[type=checkbox]')
 page.on('dialog',dialog=>dialog.accept())
 await page.click('#sync')
 await page.waitForURL('**/?drive')
 if(await page.inputValue('#mode')!=='false')throw Error('Wrong collection')
 console.log('Picker passed')
 }finally{await browser.close()}
})()
