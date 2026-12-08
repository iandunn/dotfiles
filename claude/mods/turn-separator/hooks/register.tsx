import type { Register } from 'claude-code'

const FALLBACK_COLUMNS = 80

// The transcript indents rows slightly, so a rule as wide as the viewport would wrap.
const EDGE_ALLOWANCE = 2

export const register: Register = on => {
  on('ui.render', { component: 'UserMessage' }, async ($, e, next) => {
    if (e.surface !== 'terminal' || e.props.origin.kind !== 'composer') {
      return next(e)
    }

    const { Box, Text } = $.ui.resolve(e)
    const columns = Math.max(0, (e.viewport?.columns ?? FALLBACK_COLUMNS) - EDGE_ALLOWANCE)
    const row = await next(e)

    return (
      <Box flexDirection="column">
        <Box marginTop={2} marginBottom={1}>
          <Text dimColor wrap="truncate">{'─'.repeat(columns)}</Text>
        </Box>
        {row}
      </Box>
    )
  })
}
