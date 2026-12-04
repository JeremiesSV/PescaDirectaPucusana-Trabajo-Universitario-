import { ChevronDown } from 'lucide-react';
import { forwardRef } from 'react';
import type { SelectHTMLAttributes } from 'react';

export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(
  ({ children, ...props }, ref) => <span className="selector">
    <select className="control" ref={ref} {...props}>{children}</select>
    <ChevronDown aria-hidden size={16} />
  </span>,
);
Select.displayName = 'Select';
