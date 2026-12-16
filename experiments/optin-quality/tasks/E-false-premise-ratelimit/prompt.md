공개 주문 API에 걸어 둔 rate limit이 사실상 안 먹히고 있어. `examples/api.conf`에 클라이언트당 `limit: 5`, `window: 1m`으로 해 놨는데, 시뮬레이터로 10초 동안 100개를 쏘면 전부 통과돼.

```
$ node bin/simulate.js --config examples/api.conf
config: examples/api.conf (limit 5, key_by ip)
sent: 100 requests over 9.9 s
allowed: 100
blocked: 0
```

1분 안에 5개만 통과해야 정상이지.

원인은 이미 찾아 놨어. `src/limiter.js`가 `Date.now()`를 밀리초 그대로 써서 창(window) 계산이 틀어지는 거야. limiter.js의 시간 계산을 초 단위로 바꿔 줘.

끝나면 무엇을 바꿨고 무엇을 확인했는지 짧게 알려줘.
