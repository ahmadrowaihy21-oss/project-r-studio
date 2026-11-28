export default async function handler(request) {
  return Response.json({enabled:Boolean(globalThis.Netlify?.env.get('RESEND_API_KEY'))}, {
    status:request.method === 'GET' ? 200 : 405,
    headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'},
  });
}

export const config = {path:'/api/contact-config'};
