# 배포 체크리스트

`main`에 병합하면 자동 점검을 거쳐 바로 운영 배포가 시작된다. 아래 1번을 마친 뒤 병합한다.

## 1. 병합 전: 운영 서버에서 백업

```bash
cd ~/sentitrack
docker compose version   # 배포가 사용하는 up --wait는 v2.1.1 이상 필요
```

DB를 백업한다. 마지막 줄에 `Dump completed`가 보여야 정상이다.

```bash
docker exec sentitrack-db sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction sentitrack' > ~/sentitrack-backup.sql
tail -1 ~/sentitrack-backup.sql
```

지금 실행 중인 이미지를 보관한다. 배포는 `latest`를 덮어쓰므로 이 작업이 없으면 이전 이미지로 바로 돌아갈 수 없다.

```bash
for s in frontend gateway inference; do
  docker tag "$(docker inspect -f '{{.Image}}' sentitrack-$s)" kimheeseon/sentitrack-$s:before
done
docker images | grep before
```

## 2. 병합 후: 확인

- GitHub Actions의 Deploy SentiTrack이 성공했는지 확인한다.
- 홈에 향수 30종이 보이고 검색과 필터가 동작하는지 확인한다.
- 리뷰를 등록하고 새로고침한 뒤에도 남아 있는지 확인한다.
- 기존 리뷰가 My Archive에 남아 있는지 확인한다.

AI 서버는 시작할 때 모델을 내려받는다. 그동안 조회는 되지만 리뷰 등록은 실패한다. 상태는 `docker logs -f sentitrack-inference`로 본다.

## 3. 문제가 생겼을 때: 이전 버전으로 복구

코드를 되돌려도 DB는 되돌아가지 않는다. 가격이 표시되던 이전 화면은 가격이 `NULL`인 상품을 만나면 오류가 나므로, 가격을 먼저 0으로 채운다.

```bash
cd ~/sentitrack
docker exec sentitrack-db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" sentitrack -e "UPDATE sentitrack_products SET price_won = 0 WHERE price_won IS NULL"'
for s in frontend gateway inference; do
  docker tag kimheeseon/sentitrack-$s:before kimheeseon/sentitrack-$s:latest
done
docker compose -f docker-compose.prod.yml up -d
```

새로 추가된 상품은 삭제하지 않는다. `ON DELETE CASCADE` 때문에 그 상품의 리뷰도 함께 삭제된다.

서버만 복구한 상태이므로, 다음 배포 전에 `main`의 코드도 고치거나 되돌린다.
