---
layout: default
title: Home
---

<link rel="stylesheet" href="{{ '/assets/css/learning.css' | relative_url }}">
<h1>{{ site.title | escape }}</h1>
<p>{{ site.description | escape }}</p>

{%- assign all_til = site.os | concat: site.network | concat: site.database | concat: site.datastructure | concat: site.algorithm | concat: site.backend | concat: site.ai -%}
{%- assign sorted_til = all_til | sort: "date" | reverse -%}
<section class="learning-home" aria-labelledby="learning-home-title">
  <div>
    <h2 id="learning-home-title">학습 현황</h2>
    <p>주제별 이해도와 복습 일정을 확인하세요.</p>
  </div>
  <a class="learning-link" href="{{ '/learning/' | relative_url }}">대시보드 보기 →</a>
</section>

<h2>학습 노트 ({{ sorted_til.size }}개)</h2>
<ul class="learning-categories" aria-label="카테고리별 글 수">
  <li>OS {{ site.os.size }}</li><li>Network {{ site.network.size }}</li><li>Database {{ site.database.size }}</li><li>DataStructure {{ site.datastructure.size }}</li><li>Algorithm {{ site.algorithm.size }}</li><li>Backend {{ site.backend.size }}</li><li>AI {{ site.ai.size }}</li>
</ul>
<ul class="learning-index">
{% for item in sorted_til %}
  {% assign study = nil %}
  {% if item.learning_id %}{% assign study = site.data.learning.topics[item.learning_id] %}{% endif %}
  {% assign latest = study.history | last %}
  <li>
    <strong>[{{ item.category | escape }}]</strong>
    <a href="{{ item.url | relative_url }}">{{ item.title | escape }}</a>
    <span class="learning-muted">({{ item.date | date: "%Y-%m-%d" }})</span>
    {% if latest %}<span class="learning-badge{% if latest.provisional %} is-provisional{% endif %}">{{ latest.score }}/5{% if latest.provisional %} 잠정{% endif %}</span>{% endif %}
  </li>
{% endfor %}
</ul>
