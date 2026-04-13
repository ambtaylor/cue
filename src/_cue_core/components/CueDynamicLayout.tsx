import React from 'react';
import { ModuleRegistry, ModuleDefinition } from '../registry/moduleRegistry';
import { useLayoutState } from '../hooks/useLayoutState';
import { usePreferences } from '../hooks/usePreferences';
import { CueModule } from './CueModule';

interface CueDynamicLayoutProps {
  /** Filter modules by category */
  category?: ModuleDefinition['category'];
  /** Additional class name */
  className?: string;
}

/**
 * CueDynamicLayout Component
 * 
 * Renders registered modules in a dynamic, reorderable layout.
 * Supports:
 * - Magnetic focus-to-top behavior
 * - User-defined order persistence
 * - Category filtering
 * - Animated transitions (when Framer Motion available)
 */
export const CueDynamicLayout: React.FC<CueDynamicLayoutProps> = ({
  category,
  className = '',
}) => {
  const { preferences } = usePreferences();
  const {
    order,
    handleFocus,
    toggleCollapse,
    isCollapsed,
  } = useLayoutState();

  // Get modules in the current order
  const modules = order
    .map(id => ModuleRegistry.get(id))
    .filter((m): m is ModuleDefinition => m !== undefined)
    .filter(m => !category || m.category === category);

  return (
    <div
      className={`cue-dynamic-layout ${className}`}
      data-density={preferences.viewDensity}
      data-animations={preferences.animationsEnabled}
    >
      {modules.map((module) => {
        const ModuleComponent = module.component;
        const collapsed = isCollapsed(module.id);

        return (
          <div
            key={module.id}
            className="cue-dynamic-layout-item"
            data-module-id={module.id}
          >
            <CueModule
              id={module.id}
              label={module.label}
              isCollapsed={collapsed}
              onToggle={() => toggleCollapse(module.id)}
              onFocus={() => handleFocus(module.id)}
              helpContent={
                module.metadata?.helpContent
                  ? {
                      title: `About ${module.label}`,
                      description: module.metadata.description || '',
                    }
                  : undefined
              }
            >
              <ModuleComponent />
            </CueModule>
          </div>
        );
      })}

      {modules.length === 0 && (
        <div className="cue-dynamic-layout-empty">
          <p>No modules registered for this view.</p>
        </div>
      )}
    </div>
  );
};

export default CueDynamicLayout;
