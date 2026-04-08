pkill valkey-server
sleep 2
/home/karsubba/valkey/src/valkey-server  --loadmodule /local/home/karsubba/valkey-search/.build-release/libsearch.so &
sleep 5
/home/karsubba/valkey/src/valkey-cli FT.CREATE idx:products_full ON HASH PREFIX 1 prod: SCHEMA product_title TEXT product_description TEXT product_bullet_point TEXT product_brand TAG SEPARATOR "," product_color TAG product_locale TAG
/home/karsubba/perf/valkey-benchmark -p 6379 -h localhost   --dataset /home/karsubba/perf/valkey_full_metadata_1.8M.csv   -n 1800000 -c 50  -r 1800000 --sequential   HSET "prod:{shard0}__rand_int__"     product_title "__field:product_title__"     product_description "__field:product_description__"     product_bullet_point "__field:product_bullet_point__"     product_brand "__field:product_brand__"     product_color "__field:product_color__"     product_locale "__field:product_locale__"

