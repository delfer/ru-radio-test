import type { Metadata, Viewport } from 'next';
import './globals.css';

export const metadata: Metadata = {
  metadataBase: new URL('https://radiozachet-ru.gpt26april.chatgpt.site'),
  title: 'Радиозачёт — подготовка к экзамену радиолюбителя',
  description: 'Тренажёр по 426 экзаменационным вопросам для радиолюбителей категорий 1–4.',
  applicationName: 'Радиозачёт',
  manifest: '/manifest.webmanifest',
  icons: {
    icon: [
      { url: '/favicon.svg', type: 'image/svg+xml' },
      { url: '/icon-192.png', sizes: '192x192', type: 'image/png' },
      { url: '/icon-512.png', sizes: '512x512', type: 'image/png' },
    ],
    apple: [{ url: '/icon-192.png', sizes: '192x192', type: 'image/png' }],
  },
  appleWebApp: {
    capable: true,
    statusBarStyle: 'default',
    title: 'Радиозачёт',
  },
  // Vinext currently emits only the generic mobile-web-app-capable tag.
  // Safari on iOS still needs the Apple-specific tag to launch standalone.
  other: {
    'apple-mobile-web-app-capable': 'yes',
  },
  openGraph: {
    type: 'website',
    locale: 'ru_RU',
    title: 'Радиозачёт',
    description: '426 вопросов. Категории 1–4. Тренировка, теория и статистика ошибок.',
    images: [{ url: '/og.png', width: 1731, height: 909, alt: 'Радиозачёт — 426 вопросов, категории 1–4' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Радиозачёт',
    description: '426 вопросов. Категории 1–4. Тренировка, теория и статистика ошибок.',
    images: ['/og.png'],
  },
};

export const viewport: Viewport = {
  themeColor: '#f4f0e7',
  colorScheme: 'light',
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
