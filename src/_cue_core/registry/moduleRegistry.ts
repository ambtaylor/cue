import { ComponentType } from 'react';

/**
 * Module Definition Interface
 * 
 * Defines the structure for registering modules in the Cue system.
 * Each module is a self-contained "Portal" that can be dynamically
 * positioned and reordered by users.
 */
export interface ModuleDefinition {
  /** Unique identifier (kebab-case) */
  id: string;
  /** User-facing label */
  label: string;
  /** The React component to render */
  component: ComponentType;
  /** Optional icon component */
  icon?: ComponentType;
  /** Module category for grouping */
  category: ModuleCategory;
  /** Default position in layout order */
  defaultOrder: number;
  /** Additional metadata */
  metadata?: ModuleMetadata;
}

export type ModuleCategory = 
  | 'workspace'   // Core functionality (Create, Manage, etc.)
  | 'tools'       // Utility tools (Tuning, Analysis, etc.)
  | 'settings'    // Configuration (Preferences, API Keys, etc.)
  | 'operations'; // Ops tasks (Sync, Deploy, etc.)

export interface ModuleMetadata {
  /** Brief description shown in help */
  description?: string;
  /** Path to detailed help content */
  helpContent?: string;
  /** Required permissions to access */
  requiredPermissions?: string[];
  /** Whether module supports reordering */
  supportsReorder?: boolean;
  /** Version string */
  version?: string;
}

/**
 * Module Registry
 * 
 * Central registry for all Cue modules. Decouples string identifiers
 * (saved in user preferences) from actual React components.
 */
class ModuleRegistryClass {
  private modules: Map<string, ModuleDefinition> = new Map();
  private listeners: Set<() => void> = new Set();

  /**
   * Register a new module
   */
  register(definition: ModuleDefinition): void {
    if (this.modules.has(definition.id)) {
      console.warn(`Cue: Module "${definition.id}" already registered. Overwriting.`);
    }
    this.modules.set(definition.id, definition);
    this.notifyListeners();
  }

  /**
   * Register multiple modules at once
   */
  registerAll(definitions: ModuleDefinition[]): void {
    definitions.forEach(def => this.register(def));
  }

  /**
   * Get a specific module by ID
   */
  get(id: string): ModuleDefinition | undefined {
    return this.modules.get(id);
  }

  /**
   * Get all registered modules
   */
  getAll(): ModuleDefinition[] {
    return Array.from(this.modules.values());
  }

  /**
   * Get modules by category
   */
  getByCategory(category: ModuleCategory): ModuleDefinition[] {
    return this.getAll().filter(m => m.category === category);
  }

  /**
   * Get modules sorted by default order
   */
  getSorted(): ModuleDefinition[] {
    return this.getAll().sort((a, b) => a.defaultOrder - b.defaultOrder);
  }

  /**
   * Check if a module is registered
   */
  has(id: string): boolean {
    return this.modules.has(id);
  }

  /**
   * Get the count of registered modules
   */
  get count(): number {
    return this.modules.size;
  }

  /**
   * Subscribe to registry changes
   */
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notifyListeners(): void {
    this.listeners.forEach(listener => listener());
  }

  /**
   * Clear all registrations (for testing)
   */
  clear(): void {
    this.modules.clear();
    this.notifyListeners();
  }
}

// Singleton instance
export const ModuleRegistry = new ModuleRegistryClass();

// Helper function for easier registration
export function registerModule(definition: ModuleDefinition): void {
  ModuleRegistry.register(definition);
}

export default ModuleRegistry;
