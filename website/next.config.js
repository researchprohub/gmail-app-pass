/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: ["cdn.gmailsmtpforge.com"],
    formats: ["image/avif", "image/webp"],
  },
};

module.exports = nextConfig;