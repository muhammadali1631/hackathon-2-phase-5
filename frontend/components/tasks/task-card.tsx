import { Task } from '@/types';
import { Checkbox } from '../ui/checkbox';
import { Button } from '../ui/button';
import { MoreVertical, Edit, Trash2, Calendar, Bell } from 'lucide-react';
import { format, isPast, isToday, isTomorrow, differenceInDays } from 'date-fns';

interface TaskCardProps {
  task: Task;
  onToggleComplete: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (id: string) => void;
}

// Phase V: Priority color mapping
const priorityColors = {
  low: 'bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200',
  medium: 'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200',
  high: 'bg-orange-100 dark:bg-orange-900 text-orange-800 dark:text-orange-200',
  urgent: 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200',
};

export function TaskCard({ task, onToggleComplete, onEdit, onDelete }: TaskCardProps) {
  const handleToggle = () => {
    onToggleComplete(task);
  };

  const handleEdit = () => {
    onEdit(task);
  };

  const handleDelete = () => {
    onDelete(task.id);
  };

  // Phase V: Due date formatting and status
  const getDueDateInfo = () => {
    if (!task.dueDate) return null;

    const dueDate = new Date(task.dueDate);
    const now = new Date();

    let label = '';
    let colorClass = '';
    let icon = <Calendar className="h-3 w-3" />;

    if (task.is_overdue && !task.completed) {
      const daysOverdue = Math.abs(differenceInDays(now, dueDate));
      label = `Overdue by ${daysOverdue} ${daysOverdue === 1 ? 'day' : 'days'}`;
      colorClass = 'bg-red-100 dark:bg-red-900 text-red-800 dark:text-red-200 border border-red-300 dark:border-red-700';
    } else if (isToday(dueDate)) {
      label = `Due today at ${format(dueDate, 'h:mm a')}`;
      colorClass = 'bg-orange-100 dark:bg-orange-900 text-orange-800 dark:text-orange-200 border border-orange-300 dark:border-orange-700';
    } else if (isTomorrow(dueDate)) {
      label = `Due tomorrow at ${format(dueDate, 'h:mm a')}`;
      colorClass = 'bg-yellow-100 dark:bg-yellow-900 text-yellow-800 dark:text-yellow-200 border border-yellow-300 dark:border-yellow-700';
    } else if (isPast(dueDate) && task.completed) {
      label = `Completed on ${format(dueDate, 'MMM d, yyyy')}`;
      colorClass = 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400';
    } else {
      const daysUntil = differenceInDays(dueDate, now);
      if (daysUntil <= 7) {
        label = `Due in ${daysUntil} ${daysUntil === 1 ? 'day' : 'days'}`;
        colorClass = 'bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 border border-blue-300 dark:border-blue-700';
      } else {
        label = `Due ${format(dueDate, 'MMM d, yyyy')}`;
        colorClass = 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400';
      }
    }

    return { label, colorClass, icon };
  };

  const dueDateInfo = getDueDateInfo();

  return (
    <div className={`bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4 transition-all duration-200 hover:shadow-md ${task.completed ? 'opacity-75' : ''} ${task.is_overdue && !task.completed ? 'border-l-4 border-l-red-500' : ''}`}>
      <div className="flex items-start space-x-3">
        <div className="pt-1">
          <Checkbox
            id={`task-${task.id}`}
            checked={task.completed}
            onCheckedChange={handleToggle}
            aria-label={task.completed ? `Mark task "${task.title}" as incomplete` : `Mark task "${task.title}" as complete`}
          />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className={`text-lg font-medium ${task.completed ? 'line-through text-gray-500 dark:text-gray-500' : 'text-gray-800 dark:text-gray-200'}`}>
              {task.title}
            </h3>

            {/* Phase V: Priority badge */}
            {task.priority && (
              <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium ${priorityColors[task.priority as keyof typeof priorityColors]}`}>
                {task.priority.charAt(0).toUpperCase() + task.priority.slice(1)}
              </span>
            )}

            {/* Phase V: Recurring indicator */}
            {task.is_recurring && (
              <span className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium bg-purple-100 dark:bg-purple-900 text-purple-800 dark:text-purple-200">
                🔁 Recurring
              </span>
            )}
          </div>

          {task.description && (
            <p className="mt-1 text-gray-600 dark:text-gray-400 text-sm line-clamp-2">
              {task.description}
            </p>
          )}

          {/* Phase V: Tag chips */}
          {task.tags && task.tags.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {task.tags.map((tag) => (
                <span
                  key={tag}
                  className="inline-flex items-center px-2 py-0.5 rounded-md text-xs bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800"
                >
                  {tag}
                </span>
              ))}
            </div>
          )}

          {/* Phase V: Due date and reminder info */}
          <div className="mt-2 flex items-center gap-2 flex-wrap">
            {dueDateInfo && (
              <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${dueDateInfo.colorClass}`}>
                {dueDateInfo.icon}
                {dueDateInfo.label}
              </span>
            )}

            {task.remind_at && !task.completed && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-indigo-100 dark:bg-indigo-900 text-indigo-800 dark:text-indigo-200 border border-indigo-300 dark:border-indigo-700">
                <Bell className="h-3 w-3" />
                Reminder: {format(new Date(task.remind_at), 'MMM d, h:mm a')}
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center space-x-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={handleEdit}
            aria-label="Edit task"
            className="h-8 w-8 p-0"
          >
            <Edit className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleDelete}
            aria-label="Delete task"
            className="h-8 w-8 p-0 text-red-600 hover:text-red-800 dark:text-red-400 dark:hover:text-red-300"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}