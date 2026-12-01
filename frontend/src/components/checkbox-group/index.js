import cn from 'classnames'
import styles from './styles.module.css'
import { useState } from 'react'
import { Checkbox } from '../index'

const CheckboxGroup = ({
  onUpdated,
  label,
  values = [],
  handleChange,
  className,
  labelClassName,
  tagsClassName,
  checkboxClassName,
  emptyText,
  visibleCount = 8
}) => {
  const [showAll, setShowAll] = useState(false)
  
  const visibleTags = showAll ? values : values.slice(0, visibleCount)
  const hasMore = values.length > visibleCount

  return (
    <div className={cn(styles.checkboxGroup, className)}>
      {label && (
        <div className={cn(styles.label, labelClassName)}>
          {label}
        </div>
      )}
      <div className={cn(styles.checkboxGroupItems, tagsClassName)}>
        {values.length === 0 && emptyText && (
          <div className={styles.noValues}>{emptyText}</div>
        )}
        {visibleTags.map(item => {
          return (
            <Checkbox
              key={item.id}
              id={item.id}
              value={item.value}
              name={item.name}
              color={item.color}
              onChange={handleChange}
              className={checkboxClassName}
            />
          )
        })}
      </div>
      {hasMore && (
        <button
          type="button"
          className={styles.showMoreButton}
          onClick={() => setShowAll(!showAll)}
        >
          {showAll ? 'Скрыть' : `Показать все (${values.length})`}
        </button>
      )}
    </div>
  )
}

export default CheckboxGroup