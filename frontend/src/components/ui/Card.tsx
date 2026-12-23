import React from 'react';
import { motion } from 'framer-motion';
import { clsx } from 'clsx';

interface CardProps {
  children: React.ReactNode;
  className?: string;
  hoverable?: boolean;
}

export const Card: React.FC<CardProps> = ({ children, className, hoverable = false }) => {
  return (
    <motion.div
      whileHover={hoverable ? { y: -2 } : undefined}
      transition={{ duration: 0.18 }}
      className={clsx(
        'rounded-2xl border border-charcoal bg-surface/95 p-5 shadow-subtle backdrop-blur-sm transition-colors',
        hoverable && 'hover:border-charcoal/80 hover:bg-elevated/90',
        className
      )}
    >
      {children}
    </motion.div>
  );
};
