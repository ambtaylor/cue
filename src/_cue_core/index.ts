/**
 * Cue Core - Public API
 * 
 * This file exports all public components and utilities
 * from the Cue core framework.
 * 
 * @packageDocumentation
 */

// Layout Components
export { CueLayout } from './layout/CueLayout';
export { CueSection } from './layout/CueSection';

// Module Components
export { CueModule } from './components/CueModule';
export type { EmptyStateProps, HelpPanelProps } from './components/CueModule';
export { CueDynamicLayout } from './components/CueDynamicLayout';

// Hooks
export { useCueState } from './hooks/useCueState';
export { useLayoutState } from './hooks/useLayoutState';
export { usePreferences } from './hooks/usePreferences';
export type { UserPreferences, ViewDensity, ThemeMode } from './hooks/usePreferences';

// Registry
export { CueRegistry } from './registry/CueRegistry';
export type { FeatureRegistration } from './registry/CueRegistry';

// Module Registry
export { 
  ModuleRegistry, 
  registerModule 
} from './registry/moduleRegistry';
export type { 
  ModuleDefinition, 
  ModuleCategory, 
  ModuleMetadata 
} from './registry/moduleRegistry';
