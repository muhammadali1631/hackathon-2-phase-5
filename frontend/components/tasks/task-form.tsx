import { useState, useEffect } from 'react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Task } from '@/types';
import { apiService } from '@/lib/api';
import { X, Calendar, Bell } from 'lucide-react';
import { format } from 'date-fns';

interface TaskFormProps {
  task?: Task;
  onClose: () => void;
  onSubmit: (task: Task) => void;
}

export function TaskForm({ task, onClose, onSubmit }: TaskFormProps) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [dueDate, setDueDate] = useState('');
  // Phase V: New state for priority, tags, reminders, and recurrence
  const [priority, setPriority] = useState<string>('');
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState('');
  const [remindAt, setRemindAt] = useState('');
  const [isRecurring, setIsRecurring] = useState(false);
  const [recurrenceFrequency, setRecurrenceFrequency] = useState<string>('daily');
  const [recurrenceInterval, setRecurrenceInterval] = useState<number>(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (task) {
      setTitle(task.title);
      setDescription(task.description || '');
      setDueDate(task.dueDate ? format(new Date(task.dueDate), "yyyy-MM-dd'T'HH:mm") : '');
      // Phase V: Load priority, tags, reminder, and recurrence
      setPriority(task.priority || '');
      setTags(task.tags || []);
      setRemindAt(task.remind_at ? format(new Date(task.remind_at), "yyyy-MM-dd'T'HH:mm") : '');

      if (task.recurrence_rule) {
        setIsRecurring(true);
        setRecurrenceFrequency(task.recurrence_rule.frequency || 'daily');
        setRecurrenceInterval(task.recurrence_rule.interval || 1);
      } else {
        setIsRecurring(false);
        setRecurrenceFrequency('daily');
        setRecurrenceInterval(1);
      }
    } else {
      setTitle('');
      setDescription('');
      setDueDate('');
      setPriority('');
      setTags([]);
      setRemindAt('');
      setIsRecurring(false);
      setRecurrenceFrequency('daily');
      setRecurrenceInterval(1);
    }
  }, [task]);

  const handleAddTag = () => {
    const trimmedTag = tagInput.trim();
    if (trimmedTag && !tags.includes(trimmedTag) && tags.length < 50) {
      setTags([...tags, trimmedTag]);
      setTagInput('');
    }
  };

  const handleRemoveTag = (tagToRemove: string) => {
    setTags(tags.filter(tag => tag !== tagToRemove));
  };

  const handleTagInputKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      handleAddTag();
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    // Phase V: Validate reminder is before due date
    if (remindAt && dueDate) {
      const remindDate = new Date(remindAt);
      const dueDateObj = new Date(dueDate);
      if (remindDate >= dueDateObj) {
        setError('Reminder time must be before the due date');
        setLoading(false);
        return;
      }
    }

    // Phase V: Validate reminder requires due date
    if (remindAt && !dueDate) {
      setError('A due date is required when setting a reminder');
      setLoading(false);
      return;
    }

    // Phase V: Validate recurrence requires due date
    if (isRecurring && !dueDate) {
      setError('A due date is required for recurring tasks');
      setLoading(false);
      return;
    }

    // Phase V: Validate recurrence interval
    if (isRecurring && (recurrenceInterval < 1 || recurrenceInterval > 365)) {
      setError('Recurrence interval must be between 1 and 365');
      setLoading(false);
      return;
    }

    try {
      const taskData = {
        title: title.trim(),
        description: description.trim(),
        completed: false,
        due_date: dueDate ? new Date(dueDate).toISOString() : undefined,
        // Phase V: Include priority, tags, reminder, and recurrence
        priority: priority || undefined,
        tags: tags.length > 0 ? tags : undefined,
        remind_at: remindAt ? new Date(remindAt).toISOString() : undefined,
        recurrence_rule: isRecurring && dueDate ? {
          frequency: recurrenceFrequency,
          interval: recurrenceInterval,
        } : undefined,
      };

      let result: { task: Task };

      if (task) {
        result = await apiService.updateTask(task.id, taskData);
      } else {
        result = await apiService.createTask(taskData);
      }

      onSubmit(result.task);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50 overflow-y-auto">
      <div
        className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] flex flex-col my-8 transform transition-all"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex-shrink-0 p-6 pb-4 border-b border-gray-200 dark:border-gray-700">
          <h2 className="text-xl font-bold text-gray-800 dark:text-white">
            {task ? 'Edit Task' : 'Create New Task'}
          </h2>
        </div>

        {error && (
          <div className="flex-shrink-0 mx-6 mt-4 p-3 bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 rounded-lg text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col flex-1 min-h-0">
          <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          <div>
            <label htmlFor="title" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Title *
            </label>
            <Input
              id="title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500"
              placeholder="Task title"
            />
          </div>

          <div>
            <label htmlFor="description" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Description
            </label>
            <Textarea
              id="description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500"
              placeholder="Task description (optional)"
              rows={3}
            />
          </div>

          {/* Phase V: Priority dropdown */}
          <div>
            <label htmlFor="priority" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Priority
            </label>
            <select
              id="priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            >
              <option value="">No priority</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>

          {/* Phase V: Tag input with chips */}
          <div>
            <label htmlFor="tags" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Tags
            </label>
            <div className="space-y-2">
              <div className="flex gap-2">
                <Input
                  id="tags"
                  type="text"
                  value={tagInput}
                  onChange={(e) => setTagInput(e.target.value)}
                  onKeyDown={handleTagInputKeyDown}
                  className="flex-1 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500"
                  placeholder="Add tags (press Enter or comma)"
                  maxLength={50}
                />
                <Button
                  type="button"
                  onClick={handleAddTag}
                  variant="outline"
                  className="px-3 py-2"
                  disabled={!tagInput.trim() || tags.length >= 50}
                >
                  Add
                </Button>
              </div>
              {tags.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {tags.map((tag) => (
                    <span
                      key={tag}
                      className="inline-flex items-center gap-1 px-2 py-1 bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 rounded-md text-sm"
                    >
                      {tag}
                      <button
                        type="button"
                        onClick={() => handleRemoveTag(tag)}
                        className="hover:text-blue-600 dark:hover:text-blue-300"
                      >
                        <X size={14} />
                      </button>
                    </span>
                  ))}
                </div>
              )}
              {tags.length >= 50 && (
                <p className="text-xs text-amber-600 dark:text-amber-400">Maximum 50 tags reached</p>
              )}
            </div>
          </div>

          <div>
            <label htmlFor="dueDate" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              <Calendar className="inline h-4 w-4 mr-1" />
              Due Date (optional)
            </label>
            <Input
              id="dueDate"
              type="datetime-local"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500"
            />
          </div>

          {/* Phase V: Reminder input */}
          <div>
            <label htmlFor="remindAt" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              <Bell className="inline h-4 w-4 mr-1" />
              Reminder (optional)
            </label>
            <Input
              id="remindAt"
              type="datetime-local"
              value={remindAt}
              onChange={(e) => setRemindAt(e.target.value)}
              disabled={!dueDate}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500 disabled:opacity-50 disabled:cursor-not-allowed"
            />
            {!dueDate && (
              <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                Set a due date first to enable reminders
              </p>
            )}
            {dueDate && (
              <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                Reminder must be before the due date
              </p>
            )}
          </div>

          {/* Phase V: Recurring task configuration */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
            <div className="flex items-center mb-3">
              <input
                id="isRecurring"
                type="checkbox"
                checked={isRecurring}
                onChange={(e) => setIsRecurring(e.target.checked)}
                disabled={!dueDate}
                className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded disabled:opacity-50 disabled:cursor-not-allowed"
              />
              <label htmlFor="isRecurring" className="ml-2 block text-sm font-medium text-gray-700 dark:text-gray-300">
                🔁 Make this a recurring task
              </label>
            </div>

            {!dueDate && (
              <p className="text-xs text-gray-500 dark:text-gray-400 mb-2">
                Set a due date first to enable recurring tasks
              </p>
            )}

            {isRecurring && dueDate && (
              <div className="ml-6 space-y-3 bg-gray-50 dark:bg-gray-900 p-3 rounded-md">
                <div>
                  <label htmlFor="recurrenceFrequency" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Repeat
                  </label>
                  <select
                    id="recurrenceFrequency"
                    value={recurrenceFrequency}
                    onChange={(e) => setRecurrenceFrequency(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
                  >
                    <option value="daily">Daily</option>
                    <option value="weekly">Weekly</option>
                    <option value="monthly">Monthly</option>
                    <option value="custom">Custom</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="recurrenceInterval" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Every
                  </label>
                  <div className="flex items-center gap-2">
                    <Input
                      id="recurrenceInterval"
                      type="number"
                      min="1"
                      max="365"
                      value={recurrenceInterval}
                      onChange={(e) => setRecurrenceInterval(parseInt(e.target.value) || 1)}
                      className="w-24 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500"
                    />
                    <span className="text-sm text-gray-600 dark:text-gray-400">
                      {recurrenceFrequency === 'daily' && (recurrenceInterval === 1 ? 'day' : 'days')}
                      {recurrenceFrequency === 'weekly' && (recurrenceInterval === 1 ? 'week' : 'weeks')}
                      {recurrenceFrequency === 'monthly' && (recurrenceInterval === 1 ? 'month' : 'months')}
                      {recurrenceFrequency === 'custom' && (recurrenceInterval === 1 ? 'day' : 'days')}
                    </span>
                  </div>
                </div>

                <div className="text-xs text-gray-600 dark:text-gray-400 bg-blue-50 dark:bg-blue-950 p-2 rounded border border-blue-200 dark:border-blue-800">
                  <strong>Preview:</strong> This task will repeat every {recurrenceInterval} {
                    recurrenceFrequency === 'daily' ? (recurrenceInterval === 1 ? 'day' : 'days') :
                    recurrenceFrequency === 'weekly' ? (recurrenceInterval === 1 ? 'week' : 'weeks') :
                    recurrenceFrequency === 'monthly' ? (recurrenceInterval === 1 ? 'month' : 'months') :
                    (recurrenceInterval === 1 ? 'day' : 'days')
                  } starting from the due date.
                </div>
              </div>
            )}
          </div>

          </div>

          <div className="flex-shrink-0 flex justify-end space-x-3 p-6 pt-4 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900">
            <Button
              type="button"
              variant="outline"
              onClick={onClose}
              className="px-4 py-2 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 rounded-md hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-md transition-colors"
            >
              {loading ? (task ? 'Updating...' : 'Creating...') : (task ? 'Update Task' : 'Create Task')}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}