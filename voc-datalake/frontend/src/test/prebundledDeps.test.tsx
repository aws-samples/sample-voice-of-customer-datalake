import { useState } from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Amplify } from 'aws-amplify'
import { getCurrentUser } from 'aws-amplify/auth'
import { afterEach, describe, expect, it, vi } from 'vitest'

// Pins what vitest.config.ts's `deps.optimizer` must keep while it bundles these dependencies for speed:
// one instance of what they share with the code outside the bundles.
afterEach(() => {
  vi.restoreAllMocks()
})

function Counter() {
  const [count, setCount] = useState(0)
  return <button type="button" onClick={() => setCount(count + 1)}>clicked {count}</button>
}

describe('the prebundled test dependencies', () => {
  it('user-event fires through the @testing-library/dom that @testing-library/react wraps in act()', async () => {
    // A bundled copy of @testing-library/dom would not carry React's act() wrapper, and React would warn.
    const errors = vi.spyOn(console, 'error').mockImplementation(vi.fn())
    render(<Counter />)
    await userEvent.setup().click(screen.getByRole('button'))
    expect(screen.getByRole('button')).toHaveTextContent('clicked 1')
    expect(errors.mock.calls.filter((call) => String(call[0]).includes('act('))).toStrictEqual([])
  })

  it("aws-amplify/auth reads the configuration aws-amplify's Amplify was given (one shared instance)", async () => {
    Amplify.configure({ Auth: { Cognito: { userPoolId: 'us-east-1_example', userPoolClientId: 'example-client' } } })
    // Configured: no signed-in user. A second Amplify instance in the auth bundle would say the pool is not configured.
    await expect(getCurrentUser()).rejects.toMatchObject({ name: 'UserUnAuthenticatedException' })
  })
})
