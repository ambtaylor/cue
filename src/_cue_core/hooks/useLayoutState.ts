import { useState, useEffect, useCallback } from 'react';
import { usePreferences } from './usePreferences';
import { ModuleRegistry } from '../registry/moduleRegistry';

/**
 * Layout state for the Cue system
 */
interface LayoutState {
  /** Module IDs in display order */
  order: string[];
  /** Currently focused module */
  focusedModule: string | null;
  /** Set of collapsed module IDs */
  collapsed: Set<string>;
}

/**
 * useLayoutState Hook
 * 
 * Manages the dynamic layout state including:
 * - Module order (persisted)
 * - Magnetic focus-to-top behavior
 * - Collapse/expand state
 */
export function useLayoutState() {
  const { preferences, setPreference } = usePreferences();
  
  // Initialize order from preferences or registry defaults
  const [state, setState] = useState<LayoutState>(() => {
    const savedOrder = preferences.layoutOrder;
    const registeredModules = ModuleRegistry.getSorted();
    
    // Use saved order, or default to registry order
    let order: string[];
    if (savedOrder.length > 0) {
      // Validate saved order against registered modules
      const registeredIds = new Set(registeredModules.map(m => m.id));
      const validSaved = savedOrder.filter(id => registeredIds.has(id));
      // Add any new modules not in saved order
      const newModules = registeredModules
        .filter(m => !savedOrder.includes(m.id))
        .map(m => m.id);
      order = [...validSaved, ...newModules];
    } else {
      order = registeredModules.map(m => m.id);
    }

    return {
      order,
      focusedModule: null,
      collapsed: new Set(preferences.collapsedModules),
    };
  });

  // Persist order changes
  useEffect(() => {
    setPreference('layoutOrder', state.order);
  }, [state.order, setPreference]);

  // Persist collapse changes
  useEffect(() => {
    setPreference('collapsedModules', Array.from(state.collapsed));
  }, [state.collapsed, setPreference]);

  /**
   * Handle focus - magnetically moves module to top
   */
  const handleFocus = useCallback((moduleId: string) => {
    if (!preferences.dynamicReorder) return;

    setState(prev => {
      const itemIndex = prev.order.findIndex(id => id === moduleId);
      if (itemIndex <= 0) {
        // Already at top or not found
        return { ...prev, focusedModule: moduleId };
      }

      const newOrder = [...prev.order];
      newOrder.splice(itemIndex, 1);
      newOrder.unshift(moduleId);

      return {
        ...prev,
        order: newOrder,
        focusedModule: moduleId,
      };
    });
  }, [preferences.dynamicReorder]);

  /**
   * Toggle collapse state for a module
   */
  const toggleCollapse = useCallback((moduleId: string) => {
    setState(prev => {
      const newCollapsed = new Set(prev.collapsed);
      if (newCollapsed.has(moduleId)) {
        newCollapsed.delete(moduleId);
      } else {
        newCollapsed.add(moduleId);
      }
      return { ...prev, collapsed: newCollapsed };
    });
  }, []);

  /**
   * Expand a module (and optionally focus it)
   */
  const expandModule = useCallback((moduleId: string, focus = true) => {
    setState(prev => {
      const newCollapsed = new Set(prev.collapsed);
      newCollapsed.delete(moduleId);
      return { ...prev, collapsed: newCollapsed };
    });
    
    if (focus) {
      handleFocus(moduleId);
    }
  }, [handleFocus]);

  /**
   * Collapse a module
   */
  const collapseModule = useCallback((moduleId: string) => {
    setState(prev => {
      const newCollapsed = new Set(prev.collapsed);
      newCollapsed.add(moduleId);
      return { ...prev, collapsed: newCollapsed };
    });
  }, []);

  /**
   * Check if module is collapsed
   */
  const isCollapsed = useCallback((moduleId: string) => {
    return state.collapsed.has(moduleId);
  }, [state.collapsed]);

  /**
   * Reset layout to default order
   */
  const resetLayout = useCallback(() => {
    const defaultOrder = ModuleRegistry.getSorted().map(m => m.id);
    setState(prev => ({
      ...prev,
      order: defaultOrder,
      collapsed: new Set(),
      focusedModule: null,
    }));
  }, []);

  /**
   * Move module to specific position
   */
  const moveModule = useCallback((moduleId: string, toIndex: number) => {
    setState(prev => {
      const fromIndex = prev.order.findIndex(id => id === moduleId);
      if (fromIndex === -1 || fromIndex === toIndex) return prev;

      const newOrder = [...prev.order];
      newOrder.splice(fromIndex, 1);
      newOrder.splice(toIndex, 0, moduleId);

      return { ...prev, order: newOrder };
    });
  }, []);

  return {
    order: state.order,
    focusedModule: state.focusedModule,
    handleFocus,
    toggleCollapse,
    expandModule,
    collapseModule,
    isCollapsed,
    resetLayout,
    moveModule,
  };
}

export default useLayoutState;
