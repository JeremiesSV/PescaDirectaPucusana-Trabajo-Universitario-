import { forwardRef } from 'react';
import type { ButtonHTMLAttributes } from 'react';

export const Button = forwardRef<HTMLButtonElement, ButtonHTMLAttributes<HTMLButtonElement>>(
  ({ className = '', ...props }, ref) =>
    <button type="button" className={'boton ' + className} ref={ref} {...props} />,
);
Button.displayName = 'Button';
