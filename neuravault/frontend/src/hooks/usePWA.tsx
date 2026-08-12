'use client';

import { useEffect, useState } from 'react';
import { logger } from '@/lib/logger';

export function PWAInstallPrompt() {
  useEffect(() => {
    // Register service worker
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', () => {
        navigator.serviceWorker
          .register('/service-worker.js')
          .then((registration) => {
            logger.info('Service Worker registered', { scope: registration.scope });
          })
          .catch((error) => {
            logger.error('Service Worker registration failed', error);
          });
      });
    }

    // Handle install prompt
    let deferredPrompt: any;

    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredPrompt = e;

      // Show custom install button
      const installButton = document.getElementById('pwa-install-button');
      if (installButton) {
        installButton.style.display = 'block';
        installButton.addEventListener('click', async () => {
          if (deferredPrompt) {
            deferredPrompt.prompt();
            const { outcome } = await deferredPrompt.userChoice;
            logger.info('PWA install prompt response', { outcome });
            deferredPrompt = null;
            installButton.style.display = 'none';
          }
        });
      }
    });

    // Handle successful install
    window.addEventListener('appinstalled', () => {
      logger.info('PWA installed successfully');
      deferredPrompt = null;
    });
  }, []);

  return null;
}

// Hook to check if app is installed
export function useIsPWA() {
  const [isPWA, setIsPWA] = useState(false);

  useEffect(() => {
    const checkPWA = () => {
      const isStandalone = window.matchMedia('(display-mode: standalone)').matches;
      const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
      const isIOSStandalone = (window.navigator as any).standalone === true;

      setIsPWA(isStandalone || (isIOS && isIOSStandalone));
    };

    checkPWA();
  }, []);

  return isPWA;
}

// Hook to check online status
export function useOnlineStatus() {
  const [isOnline, setIsOnline] = useState(true);

  useEffect(() => {
    setIsOnline(navigator.onLine);

    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  return isOnline;
}
