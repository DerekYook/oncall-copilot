# 개발 기록

막혔을 때 바로 적고, 블로그 글은 여기서 골라 다듬습니다.
에러 메시지와 실행한 명령은 **그때 바로** 복사해 두세요. 나중에는 재현이 안 됩니다.

## 템플릿

```
### YYYY-MM-DD 제목 (증상을 한 줄로)
- 하려던 것:
- 증상: (에러 메시지 그대로)
- 시도한 것: (안 된 것도 적기. 블로그에서 가장 읽히는 부분)
- 원인:
- 해결:
- 배운 점:
```

---

### 2026-12-01 kubectl 이 localhost:8080 으로 접속하려 함
- 하려던 것: kind 클러스터에 nginx 배포
- 증상:
  ```
  error: failed to create deployment: Post "http://localhost:8080/apis/apps/v1/...":
  dial tcp [::1]:8080: connectex: No connection could be made because the target machine actively refused it.
  ```
- 시도한 것:
- 원인: kubeconfig 를 찾지 못하면 kubectl 은 기본값 localhost:8080 으로 접속한다. (내 경우 실제 원인은?)
- 해결:
- 배운 점:
