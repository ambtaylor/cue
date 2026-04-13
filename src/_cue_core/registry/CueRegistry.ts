import { ComponentType } from 'react';

/**
 * Cue Feature Registry
 * 
 * Provides runtime registration and lookup of Cue features.
 * This complements the static cue.config.ts with dynamic capabilities.
 */

export interface FeatureRegistration {
  id: string;
  label: string;
  component: ComponentType;
  metadata?: {
    version?: string;
    author?: string;
    description?: string;
    dependencies?: string[];
  };
}

class CueRegistryClass {
  private features: Map<string, FeatureRegistration> = new Map();
  private listeners: Set<() => void> = new Set();

  /**
   * Register a new feature
   */
  register(feature: FeatureRegistration): void {
    if (this.features.has(feature.id)) {
      console.warn(`Cue: Feature "${feature.id}" is already registered. Overwriting.`);
    }
    this.features.set(feature.id, feature);
    this.notifyListeners();
  }

  /**
   * Unregister a feature
   */
  unregister(id: string): boolean {
    const result = this.features.delete(id);
    if (result) {
      this.notifyListeners();
    }
    return result;
  }

  /**
   * Get a specific feature by ID
   */
  get(id: string): FeatureRegistration | undefined {
    return this.features.get(id);
  }

  /**
   * Get all registered features
   */
  getAll(): FeatureRegistration[] {
    return Array.from(this.features.values());
  }

  /**
   * Check if a feature is registered
   */
  has(id: string): boolean {
    return this.features.has(id);
  }

  /**
   * Get feature count
   */
  get count(): number {
    return this.features.size;
  }

  /**
   * Subscribe to registry changes
   */
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Notify all listeners of changes
   */
  private notifyListeners(): void {
    this.listeners.forEach(listener => listener());
  }

  /**
   * Clear all registrations (useful for testing)
   */
  clear(): void {
    this.features.clear();
    this.notifyListeners();
  }
}

// Singleton instance
export const CueRegistry = new CueRegistryClass();

export default CueRegistry;
