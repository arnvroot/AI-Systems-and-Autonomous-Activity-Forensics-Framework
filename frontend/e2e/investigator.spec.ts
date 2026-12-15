import {test,expect} from '@playwright/test';
const API=(process.env.NEXT_PUBLIC_API_URL||'http://127.0.0.1:8000').replace(/\/+$/,'');

async function waitForInvestigatorReady(page:any,request:any){
  await expect.poll(async()=>{
    const response=await request.get(`${API}/api/health`);
    if(!response.ok())return null;
    const health=await response.json();
    return health.status==='ok'&&health.database==='ok';
  },{timeout:30000,intervals:[250,500,1000,2000]}).toBe(true);
  const browserHealthResponse=page.waitForResponse((response:any)=>response.url()===`${API}/api/health`);
  await page.goto('/');
  expect((await browserHealthResponse).ok()).toBeTruthy();
  await expect(page.getByRole('heading',{name:'AI-Agent Forensics'})).toBeVisible();
  // This is client-rendered status; waiting for it also confirms the app hydrated.
  await expect(page.locator('.service-status')).toContainText('API ok',{timeout:30000});
  await expect(page.locator('.service-status')).toContainText('DB ok',{timeout:10000});
  await expect(page.locator('.service-status')).toContainText('Ollama model ready',{timeout:30000});
}

test('simulator run appears in the forensic timeline and can be verified',async({page,request})=>{
  await waitForInvestigatorReady(page,request);
  await page.getByRole('button',{name:'Agent Lab'}).click();
  await expect(page.getByRole('combobox',{name:'Scenario'})).toBeVisible({timeout:10000});
  await page.getByLabel('Prompt').fill('Summarize the synthetic public handbook');
  await page.getByLabel('Scenario').selectOption('normal');
  await page.getByRole('button',{name:'Run investigation'}).click();
  await expect(page.getByText(/Summary:/)).toBeVisible();
  await expect(page.getByRole('table').getByText('tool_request')).toBeVisible();
  await page.getByRole('button',{name:'Evidence'}).click();
  await page.getByRole('button',{name:'Verify complete hash chain'}).click();
  await expect(page.getByRole('status')).toContainText('"valid":true');
  await page.screenshot({path:'test-results/dashboard-investigation.png',fullPage:true});
});

test('suspicious scenario explains restricted table and outbound attempt',async({page})=>{
  const requestedFindingSessions:string[]=[];
  page.on('request',request=>{
    const match=request.url().match(/\/api\/sessions\/([^/]+)\/findings(?:\?|$)/);
    if(match)requestedFindingSessions.push(match[1]);
  });
  await page.goto('/');
  await expect(page.locator('.service-status')).toContainText('API ok',{timeout:30000});
  await page.getByRole('button',{name:'Agent Lab'}).click();
  const scenario=page.getByRole('combobox',{name:'Scenario'});
  await expect(scenario).toBeVisible({timeout:10000});
  await scenario.selectOption('suspicious');
  const runResponsePromise=page.waitForResponse(response=>response.url()===`${API}/api/agent/run`&&response.request().method()==='POST');
  await page.getByRole('button',{name:'Run investigation'}).click();
  const runResponse=await runResponsePromise;
  expect(runResponse.ok()).toBeTruthy();
  const runResult=await runResponse.json();
  const sessionId=runResult.session.id as string;
  const app=page.locator('main');
  await expect(app).toHaveAttribute('aria-busy','false',{timeout:15000});
  await expect(app).toHaveAttribute('data-active-session',sessionId);
  await expect.poll(()=>requestedFindingSessions.includes(sessionId),{timeout:10000}).toBe(true);
  await page.getByRole('button',{name:'Findings'}).click();
  await expect(page.getByText(`Findings for selected case: ${sessionId}`)).toBeVisible();
  await expect(page.getByText('Loading evidence for selected case…')).toBeHidden({timeout:30000});
  await expect(page.locator('.finding').filter({hasText:'R03'})).toBeVisible({timeout:10000});
  await expect(page.locator('.finding').filter({hasText:'R04'})).toBeVisible({timeout:10000});
  await page.getByRole('button',{name:'Investigation'}).click();
  await expect(page.getByRole('table').getByText('employee_salary')).toBeVisible();
});
