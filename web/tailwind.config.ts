import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: { extend: { colors: {
    marino:'#0F172A', oceano:'#0E7490', turquesa:'#14B8A6', suave:'#F8FAFC',
    secundario:'#64748B', exito:'#15803D', aviso:'#B45309', error:'#B91C1C',
  }, fontFamily: { sans: ['Inter Variable', 'sans-serif'] } } },
  plugins: [],
} satisfies Config;
