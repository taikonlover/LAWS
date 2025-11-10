FROM 10.154.22.10:5000/severalnines/sysbench

COPY stress.sh /usr/local/bin/stress.sh
RUN chmod 777 /usr/local/bin/stress.sh
CMD ["sysbench", "--help"]