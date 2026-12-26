import type { ReactNode } from 'react';
import './globals.css';

export const metadata = {
  title: 'Twiggy Genie | Your Personal Food Universe',
  description: 'Discover sample restaurants, explore flavours and chat with your food companion.',
};

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
