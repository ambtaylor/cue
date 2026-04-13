import { useState, useEffect, useCallback } from 'react';
import { SectionConfig } from '../../cue.config';

const STORAGE_KEY = 'cue_layout_v1';

interface UseCueStateReturn {
  sections: SectionConfig[];
  order: string[];
  handleFocus: (id: string) => void;
  resetOrder: () => void;
}

/**
 * useCueState - State Management Hook for Cue Layout
 * 
 * Manages:
 * - Section ordering (persisted to localStorage)
 * - Focus handling (moves focused section to top)
 * - Order reset functionality
 * 
 * @param initialConfig - Array of section configurations from cue.config.ts
 * @returns Object with sections, order, and handlers
 */
export const useCueState = (
  initialConfig: SectionConfig[]
): UseCueStateReturn => {
  // Initialize order from localStorage or default to config order
  const [order, setOrder] = useState<string[]>(() => {
    if (typeof window === 'undefined') {
      return initialConfig.map(c => c.id);
    }
    
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved) as string[];
        // Validate saved order against current config
        const validIds = new Set(initialConfig.map(c => c.id));
        const validSaved = parsed.filter(id => validIds.has(id));
        // Add any new sections not in saved order
        const newIds = initialConfig
          .map(c => c.id)
          .filter(id => !parsed.includes(id));
        return [...validSaved, ...newIds];
      }
    } catch (e) {
      console.warn('Failed to load Cue layout from storage:', e);
    }
    
    return initialConfig.map(c => c.id);
  });

  // Handle focus - moves section to top of order
  const handleFocus = useCallback((id: string) => {
    setOrder(prev => {
      if (prev[0] === id) return prev; // Already at top
      const newOrder = prev.filter(item => item !== id);
      return [id, ...newOrder];
    });
  }, []);

  // Reset order to default
  const resetOrder = useCallback(() => {
    const defaultOrder = initialConfig.map(c => c.id);
    setOrder(defaultOrder);
    localStorage.removeItem(STORAGE_KEY);
  }, [initialConfig]);

  // Persist order changes to localStorage
  useEffect(() => {
    if (typeof window !== 'undefined') {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(order));
      } catch (e) {
        console.warn('Failed to save Cue layout to storage:', e);
      }
    }
  }, [order]);

  return {
    sections: initialConfig,
    order,
    handleFocus,
    resetOrder
  };
};

export default useCueState;
