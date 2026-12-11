const isVercel = process.env.VERCEL === '1' || Boolean(process.env.VERCEL_ENV);

function getBackendOrigin() {
  const configuredUrl = process.env.BACKEND_INTERNAL_URL;
  if (!isVercel) {
    return configuredUrl?.replace(/\/+$/, '') || 'http://127.0.0.1:8000';
  }

  const message = 'Set BACKEND_INTERNAL_URL to the hosted FastAPI HTTPS origin in Vercel.';
  let backend;
  try {
    backend = new URL(configuredUrl);
  } catch {
    throw new Error(message);
  }

  const hostname = backend.hostname.replace(/\.$/, '');
  if (backend.protocol !== 'https:' ||
      hostname === 'localhost' || hostname.endsWith('.localhost') ||
      hostname.startsWith('127.') || hostname === '[::1]' ||
      backend.username || backend.password || backend.pathname !== '/' ||
      backend.search || backend.hash) {
    throw new Error(message);
  }

  return backend.origin;
}

const backendOrigin = getBackendOrigin();

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  ...(isVercel && {
    env: {
      NEXT_PUBLIC_API_BASE_URL: '/api/v1',
      NEXT_PUBLIC_API_URL: '/api/v1',
    },
  }),
  async rewrites() {
    return [
      {
        source: '/api/v1/:path*',
        destination: `${backendOrigin}/api/v1/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
