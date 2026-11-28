import test, {after} from 'node:test';
import assert from 'node:assert/strict';
import handler from '../netlify/functions/service-request.mjs';
import availability from '../netlify/functions/contact-config.mjs';

const originalFetch = globalThis.fetch;
const originalNetlify = globalThis.Netlify;
after(() => {globalThis.fetch=originalFetch;globalThis.Netlify=originalNetlify;});
globalThis.Netlify = {env:{get:()=>'test-only-key'}};
const payload = {requestId:'89f04dd5-92eb-4a77-bdb4-fd79165c9520',service:'apps',name:'اختبار <script>',phone:'٠٥٠٠٠٠٠٠٠٠',email:'customer@example.com',brief:'طلب <img src=x onerror=alert(1)>',language:'ar',website:'',consent:true};
const request = (data=payload, extra={}) => new Request('https://studio.sportixpartners.com/api/service-request',{method:'POST',headers:{origin:'https://studio.sportixpartners.com','content-type':'application/json',...extra},body:JSON.stringify(data)});

test('sends both messages, escapes customer content and uses stable idempotency keys', async () => {
  const calls=[];
  globalThis.fetch=async (url, options)=>{calls.push({url,options,body:JSON.parse(options.body)});return Response.json({id:'email-'+calls.length});};
  const response=await handler(request());
  assert.equal(response.status,200);
  assert.deepEqual(await response.json(),{ok:true,requestId:payload.requestId,confirmationSent:true});
  assert.equal(calls.length,2);
  assert.equal(calls[0].url,'https://api.resend.com/emails');
  assert.deepEqual(calls[0].body.to,['ahmad.rowaihy@gmail.com']);
  assert.equal(calls[0].body.reply_to,payload.email);
  assert.match(calls[0].body.html,/&lt;img/);
  assert.doesNotMatch(calls[0].body.html,/<script>|<img/);
  assert.match(calls[0].body.text,/\+966500000000/);
  assert.equal(calls[1].body.reply_to,'ahmad.rowaihy@gmail.com');
  assert.doesNotMatch(calls[1].body.text,/<img|اختبار/);
  await handler(request());
  assert.equal(calls[0].options.headers['Idempotency-Key'],calls[2].options.headers['Idempotency-Key']);
  assert.equal(calls[1].options.headers['Idempotency-Key'],calls[3].options.headers['Idempotency-Key']);
  assert.equal(calls[0].options.body,calls[2].options.body);
});

test('does not show success or send confirmation if admin delivery is rejected',async()=>{
  let calls=0;
  globalThis.fetch=async()=>{calls++;return Response.json({message:'unavailable'},{status:500});};
  const response=await handler(request());
  assert.equal(response.status,502);assert.equal((await response.json()).ok,false);assert.equal(calls,1);
});

test('preserves success when only the customer confirmation fails',async()=>{
  let calls=0;
  globalThis.fetch=async()=>++calls===1?Response.json({id:'admin-accepted'}):Response.json({error:'failure'},{status:500});
  const response=await handler(request());
  assert.deepEqual(await response.json(),{ok:true,requestId:payload.requestId,confirmationSent:false});
});

test('keeps concurrent idempotent requests retryable and distinguishes changed payloads',async()=>{
  globalThis.fetch=async()=>Response.json({name:'concurrent_idempotent_requests'},{status:409});
  assert.equal((await handler(request())).status,502);
  globalThis.fetch=async()=>Response.json({name:'invalid_idempotent_request'},{status:409});
  assert.equal((await handler(request())).status,409);
});

test('rejects invalid input, spam, cross-origin and oversized requests before sending',async()=>{
  globalThis.fetch=async()=>{assert.fail('Invalid requests must not send email');};
  for(const data of [{...payload,consent:false},{...payload,website:'spam'},{...payload,service:'arbitrary'},{...payload,name:'a\r\nb'},{...payload,email:'a@b.com\r\nbcc:x@y.com'},{...payload,requestId:'bad-id'}]) assert.equal((await handler(request(data))).status,400);
  assert.equal((await handler(request(payload,{origin:'https://evil.example'}))).status,403);
  assert.equal((await handler(request({...payload,brief:'a'.repeat(17_000)}))).status,413);
});

test('availability and submission remain closed without the key',async()=>{
  globalThis.Netlify={env:{get:()=>undefined}};
  assert.deepEqual(await (await availability(new Request('https://studio.sportixpartners.com/api/contact-config'))).json(),{enabled:false});
  assert.equal((await handler(request())).status,503);
  globalThis.Netlify={env:{get:()=>'test-only-key'}};
});
