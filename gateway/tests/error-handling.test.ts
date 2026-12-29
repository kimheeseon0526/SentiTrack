import { test } from 'node:test';
import assert from 'node:assert/strict';

Object.assign(process.env, {
  DB_HOST: '127.0.0.1', DB_PORT: '1', DB_USER: 'x', DB_PASSWORD: 'x', JWT_SECRET: 'x', RESEND_API_KEY: 're_x',
});
const { createApp } = await import('../src/app.ts');
const { registerAuthRoutes } = await import('../src/authRoutes.ts');

const app = createApp(false);
await registerAuthRoutes(app);

const post = (url: string, payload?: string) =>
  app.inject({ method: 'POST', url, payload, headers: payload ? { 'content-type': 'application/json' } : {} });

test('malformed bodies are the client\'s fault (400), not a server error', async () => {
  for (const url of ['/api/auth/signup/request', '/api/auth/signup/verify', '/api/auth/login']) {
    for (const payload of ['null', '[]', '{"email":123}', '{broken', undefined]) {
      const response = await post(url, payload);
      assert.equal(response.statusCode, 400, `${url} ${payload}`);
      assert.equal(typeof response.json().error, 'string');
    }
  }
});

test('missing fields keep their existing messages', async () => {
  const response = await post('/api/auth/login', '{}');
  assert.equal(response.statusCode, 400);
  assert.equal(response.json().error, 'email and password are required');
});

test('unexpected errors do not reveal internal details', async () => {
  const response = await post('/api/auth/signup/request', '{"email":"a@example.com","password":"12345678"}');
  assert.equal(response.statusCode, 500);
  assert.deepEqual(response.json(), { error: 'internal server error' });
});
