import { motion } from "framer-motion";
import { type ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
  variant?: "panel" | "deep" | "card";
};

export function GlassPanel({ children, className = "", variant = "panel" }: Props) {
  const baseClass = variant === "card" ? "glass-card" : variant === "deep" ? "glass-deep" : "glass-panel";
  return (
    <motion.div
      className={`${baseClass} p-6 ${className}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  );
}
