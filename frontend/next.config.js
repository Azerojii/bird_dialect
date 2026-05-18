/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    // allow base64 data URIs
    dangerouslyAllowSVG: true,
  },
  transpilePackages: ['leaflet', 'react-leaflet'],
};

module.exports = nextConfig;
