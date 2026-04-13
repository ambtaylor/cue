import { useState, useEffect, useCallback } from 'react';

const STORAGE_KEY = 'cue_user_preferences_v1';

/**
 * View density options for tables and lists
 */
export type ViewDensity = 'comfortable' | 'compact' | 'dense';

/**
 * Theme options
 */
export type ThemeMode = 'light' | 'dark' | 'system';

/**
 * Pinned module configuration
 */
export interface PinnedModule {
  moduleId: string;
  navPosition: number;
  isPage: boolean;
}

/**
 * User preferences schema
 */
export interface UserPreferences {
  // Layout
  dynamicReorder: boolean;
  layoutOrder: string[];
  pinnedModules: PinnedModule[];
  collapsedModules: string[];

  // Display
  viewDensity: ViewDensity;
  theme: ThemeMode;
  animationsEnabled: boolean;

  // Features
  keyboardShortcutsEnabled: boolean;
  hasCompletedOnboarding: boolean;
  dismissedTips: string[];
}

/**
 * Stored preferences with metadata
 */
interface StoredPreferences {
  version: number;
  preferences: UserPreferences;
  updatedAt: string;
}

/**
 * Default preferences
 */
const DEFAULT_PREFERENCES: UserPreferences = {
  dynamicReorder: true,
  layoutOrder: [],
  pinnedModules: [],
  collapsedModules: [],
  viewDensity: 'comfortable',
  theme: 'system',
  animationsEnabled: true,
  keyboardShortcutsEnabled: true,
  hasCompletedOnboarding: false,
  dismissedTips: [],
};

/**
 * Load preferences from storage
 */
function loadFromStorage(): UserPreferences {
  if (typeof window === 'undefined') {
    return DEFAULT_PREFERENCES;
  }

  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (!stored) return DEFAULT_PREFERENCES;

    const parsed: StoredPreferences = JSON.parse(stored);
    // Merge with defaults to handle new fields
    return { ...DEFAULT_PREFERENCES, ...parsed.preferences };
  } catch (error) {
    console.warn('Failed to load Cue preferences:', error);
    return DEFAULT_PREFERENCES;
  }
}

/**
 * Save preferences to storage
 */
function saveToStorage(preferences: UserPreferences): void {
  if (typeof window === 'undefined') return;

  try {
    const stored: StoredPreferences = {
      version: 1,
      preferences,
      updatedAt: new Date().toISOString(),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
  } catch (error) {
    console.warn('Failed to save Cue preferences:', error);
  }
}

/**
 * usePreferences Hook
 * 
 * Manages user preferences with localStorage persistence.
 * Supports backend sync when configured.
 */
export function usePreferences() {
  const [preferences, setPreferencesState] = useState<UserPreferences>(loadFromStorage);

  // Persist changes
  useEffect(() => {
    saveToStorage(preferences);
  }, [preferences]);

  // Update a single preference
  const setPreference = useCallback(<K extends keyof UserPreferences>(
    key: K,
    value: UserPreferences[K]
  ) => {
    setPreferencesState(prev => ({ ...prev, [key]: value }));
  }, []);

  // Update multiple preferences
  const setPreferences = useCallback((updates: Partial<UserPreferences>) => {
    setPreferencesState(prev => ({ ...prev, ...updates }));
  }, []);

  // Reset to defaults
  const resetPreferences = useCallback(() => {
    setPreferencesState(DEFAULT_PREFERENCES);
    localStorage.removeItem(STORAGE_KEY);
  }, []);

  // Dismiss a tip
  const dismissTip = useCallback((tipId: string) => {
    setPreferencesState(prev => ({
      ...prev,
      dismissedTips: [...prev.dismissedTips, tipId],
    }));
  }, []);

  // Complete onboarding
  const completeOnboarding = useCallback(() => {
    setPreferencesState(prev => ({
      ...prev,
      hasCompletedOnboarding: true,
    }));
  }, []);

  return {
    preferences,
    setPreference,
    setPreferences,
    resetPreferences,
    dismissTip,
    completeOnboarding,
  };
}

export default usePreferences;
